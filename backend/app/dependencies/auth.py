from dataclasses import dataclass
from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db, get_supabase_admin
from app.schemas.auth import UserProfile

bearer_scheme = HTTPBearer(auto_error=False)


def _signed_avatar_url(avatar_path: Optional[str]) -> Optional[str]:
    if not avatar_path:
        return None
    try:
        sb = get_supabase_admin()
        settings = get_settings()
        res = sb.storage.from_(settings.STORAGE_BUCKET).create_signed_url(avatar_path, 604800)
        if isinstance(res, dict):
            return res.get("signedURL") or res.get("signedUrl")
        return getattr(res, "signed_url", None) or getattr(res, "signedURL", None)
    except Exception:
        return None


def load_user_profile(db: Session, user_id: str, email: Optional[str]) -> UserProfile:
    row = (
        db.execute(
            text(
                """
                SELECT
                    p.id,
                    p.organization_id,
                    o.name AS organization_name,
                    p.department_id,
                    d.name AS department_name,
                    d.code AS department_code,
                    p.full_name,
                    p.job_title,
                    p.avatar_path,
                    p.role,
                    p.created_at
                FROM public.profiles p
                JOIN public.organizations o ON o.id = p.organization_id
                LEFT JOIN public.departments d ON d.id = p.department_id
                WHERE p.id = :uid
                """
            ),
            {"uid": user_id},
        )
        .mappings()
        .first()
    )

    if not row:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User profile is not provisioned in an organization",
        )

    return UserProfile(
        id=UUID(str(row["id"])),
        email=email,
        organization_id=UUID(str(row["organization_id"])),
        organization_name=row["organization_name"],
        department_id=UUID(str(row["department_id"])) if row["department_id"] else None,
        department_name=row["department_name"],
        department_code=row["department_code"],
        full_name=row["full_name"],
        job_title=row["job_title"],
        avatar_url=_signed_avatar_url(row["avatar_path"]),
        role=row["role"],
        created_at=row["created_at"],
    )


@dataclass
class AuthContext:
    access_token: str
    user: UserProfile


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthContext:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
        )

    token = credentials.credentials
    sb = get_supabase_admin()
    try:
        user_resp = sb.auth.get_user(token)
        auth_user = user_resp.user
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc

    if not auth_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        )

    profile = load_user_profile(db, str(auth_user.id), auth_user.email)
    return AuthContext(access_token=token, user=profile)


def require_org_admin(ctx: AuthContext = Depends(get_current_user)) -> AuthContext:
    if ctx.user.role != "organization_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization Admin privileges required",
        )
    return ctx
