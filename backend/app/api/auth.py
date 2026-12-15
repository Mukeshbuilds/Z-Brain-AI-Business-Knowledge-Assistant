from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db, get_supabase_admin
from app.dependencies.auth import AuthContext, get_current_user, load_user_profile
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    RegisterResponse,
    UserProfile,
)
from app.utils.audit import record_audit_log
from app.utils.email import send_welcome_email
from app.utils.rate_limit import rate_limit_auth

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _load_profile(db: Session, user_id: str, email: str | None) -> UserProfile:
    return load_user_profile(db, user_id, email)


@router.post("/login", response_model=AuthResponse, dependencies=[Depends(rate_limit_auth)])
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    sb = get_supabase_admin()
    try:
        res = sb.auth.sign_in_with_password({"email": payload.email, "password": payload.password})
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        ) from exc

    if not res.session or not res.user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication failed")

    profile = _load_profile(db, str(res.user.id), res.user.email)

    if payload.account_type == "admin" and profile.role != "organization_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. This account does not have Organization Admin privileges.",
        )
    if payload.account_type == "employee" and profile.role != "employee":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is an Organization Admin. Please select Admin Login.",
        )

    record_audit_log(
        db,
        organization_id=profile.organization_id,
        user_id=profile.id,
        action="user_login",
        resource_type="profile",
        resource_id=profile.id,
    )
    return AuthResponse(
        access_token=res.session.access_token,
        refresh_token=res.session.refresh_token,
        user=profile,
    )


@router.post("/register", response_model=RegisterResponse, dependencies=[Depends(rate_limit_auth)])
def register(payload: RegisterRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    settings = get_settings()
    sb = get_supabase_admin()

    # Resolve target organization (default to existing single org if omitted)
    org_row = (
        db.execute(
            text("SELECT id FROM public.organizations ORDER BY created_at ASC LIMIT 1")
        ).first()
        if not payload.organization_id
        else db.execute(
            text("SELECT id FROM public.organizations WHERE id = :oid"),
            {"oid": str(payload.organization_id)},
        ).first()
    )
    if not org_row:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid organization")
    org_id = UUID(str(org_row[0]))

    dept_id = None
    dept_name = None
    if payload.department_id:
        dept_row = (
            db.execute(
                text("SELECT id, name FROM public.departments WHERE id = :did AND organization_id = :oid"),
                {"did": str(payload.department_id), "oid": str(org_id)},
            )
            .mappings()
            .first()
        )
        if not dept_row:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid department for organization")
        dept_id = UUID(str(dept_row["id"]))
        dept_name = dept_row["name"]

    try:
        # Use sign_up so Supabase Auth automatically sends confirmation/welcome email to the user's inbox
        created = sb.auth.sign_up(
            {
                "email": payload.email,
                "password": payload.password,
                "options": {
                    "data": {"full_name": payload.full_name.strip()},
                    "email_redirect_to": f"{settings.FRONTEND_URL}/login",
                },
            }
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Registration failed: {exc}",
        ) from exc

    if not created.user or (hasattr(created.user, "identities") and created.user.identities == []):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    uid = str(created.user.id)
    try:
        db.execute(
            text(
                """
                INSERT INTO public.profiles (id, organization_id, department_id, full_name, role)
                VALUES (:uid, :oid, :did, :full_name, 'employee')
                """
            ),
            {
                "uid": uid,
                "oid": str(org_id),
                "did": str(dept_id) if dept_id else None,
                "full_name": payload.full_name.strip(),
            },
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        try:
            sb.auth.admin.delete_user(uid)
        except Exception:
            pass
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Profile creation failed: {exc}") from exc

    profile = _load_profile(db, uid, payload.email)
    record_audit_log(
        db,
        organization_id=org_id,
        user_id=profile.id,
        action="user_registered",
        resource_type="profile",
        resource_id=profile.id,
    )

    background_tasks.add_task(
        send_welcome_email,
        to_email=payload.email,
        full_name=payload.full_name.strip(),
        department_name=dept_name,
    )

    if created.session:
        return RegisterResponse(
            access_token=created.session.access_token,
            refresh_token=created.session.refresh_token,
            user=profile,
            email_confirmation_required=False,
            message="Registration successful! A welcome email has been sent to your inbox.",
        )

    return RegisterResponse(
        access_token=None,
        refresh_token=None,
        user=profile,
        email_confirmation_required=True,
        message="Registration successful! Please check your email inbox to confirm your account before signing in.",
    )


@router.post("/logout")
def logout(ctx: AuthContext = Depends(get_current_user)):
    return {"message": "Logged out successfully"}


@router.post("/forgot-password", dependencies=[Depends(rate_limit_auth)])
def forgot_password(payload: ForgotPasswordRequest):
    sb = get_supabase_admin()
    try:
        sb.auth.reset_password_for_email(payload.email)
    except Exception:
        pass
    return {"message": "If an account exists for that email, a password reset link has been sent."}


@router.get("/me", response_model=UserProfile)
def me(ctx: AuthContext = Depends(get_current_user)):
    return ctx.user


@router.patch("/profile", response_model=UserProfile)
def update_profile(
    payload: ProfileUpdateRequest,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updates = []
    params = {"uid": str(ctx.user.id)}
    if payload.full_name is not None:
        updates.append("full_name = :full_name")
        params["full_name"] = payload.full_name.strip()
    if payload.job_title is not None:
        updates.append("job_title = :job_title")
        params["job_title"] = payload.job_title.strip() or None

    if updates:
        db.execute(text(f"UPDATE public.profiles SET {', '.join(updates)} WHERE id = :uid"), params)
        db.commit()

    return load_user_profile(db, str(ctx.user.id), ctx.user.email)


@router.post("/profile/avatar", response_model=UserProfile)
async def upload_profile_avatar(
    file: UploadFile = File(...),
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    allowed = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}
    ext = file.filename.rsplit(".", 1)[-1].lower() if file.filename and "." in file.filename else ""
    if ext not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PNG, JPG, JPEG, and WEBP images are supported.",
        )

    content = await file.read()
    if not content or len(content) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile photo must be non-empty and at most 5 MB.",
        )

    settings = get_settings()
    sb = get_supabase_admin()
    avatar_path = f"{ctx.user.organization_id}/avatars/{ctx.user.id}.{ext}"

    try:
        sb.storage.from_(settings.STORAGE_BUCKET).upload(
            path=avatar_path,
            file=content,
            file_options={"content-type": allowed[ext], "upsert": "true"},
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Storage upload failed: {exc}",
        ) from exc

    try:
        db.execute(
            text("UPDATE public.profiles SET avatar_path = :apath WHERE id = :uid"),
            {"apath": avatar_path, "uid": str(ctx.user.id)},
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Profile update failed: {exc}",
        ) from exc

    return load_user_profile(db, str(ctx.user.id), ctx.user.email)


@router.get("/public-departments")
def public_departments(db: Session = Depends(get_db)):
    rows = (
        db.execute(
            text(
                """
                SELECT d.id, d.name, d.code, d.organization_id
                FROM public.departments d
                ORDER BY d.name ASC
                """
            )
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]
