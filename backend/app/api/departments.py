from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import AuthContext, get_current_user, require_org_admin
from app.schemas.admin import DepartmentCreate, DepartmentOut
from app.utils.audit import record_audit_log

router = APIRouter(prefix="/api/departments", tags=["departments"])


@router.get("", response_model=List[DepartmentOut])
def list_departments(
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.execute(
            text(
                """
                SELECT
                    dept.id, dept.organization_id, dept.name, dept.code, dept.description, dept.created_at,
                    (SELECT count(*) FROM public.documents d WHERE d.department_id = dept.id) AS document_count
                FROM public.departments dept
                WHERE dept.organization_id = :org_id
                ORDER BY dept.name ASC
                """
            ),
            {"org_id": str(ctx.user.organization_id)},
        )
        .mappings()
        .all()
    )
    return [
        DepartmentOut(
            id=UUID(str(r["id"])),
            organization_id=UUID(str(r["organization_id"])),
            name=r["name"],
            code=r["code"],
            description=r["description"],
            document_count=int(r["document_count"] or 0),
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.post("", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    try:
        row = (
            db.execute(
                text(
                    """
                    INSERT INTO public.departments (organization_id, name, code, description)
                    VALUES (:org_id, :name, :code, :desc)
                    RETURNING id, organization_id, name, code, description, created_at
                    """
                ),
                {
                    "org_id": str(ctx.user.organization_id),
                    "name": payload.name.strip(),
                    "code": payload.code.strip().upper(),
                    "desc": payload.description,
                },
            )
            .mappings()
            .one()
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Could not create department: {exc}") from exc

    dept_id = UUID(str(row["id"]))
    record_audit_log(
        db,
        organization_id=ctx.user.organization_id,
        user_id=ctx.user.id,
        action="department_created",
        resource_type="department",
        resource_id=dept_id,
        details={"code": row["code"], "name": row["name"]},
    )
    return DepartmentOut(
        id=dept_id,
        organization_id=UUID(str(row["organization_id"])),
        name=row["name"],
        code=row["code"],
        description=row["description"],
        document_count=0,
        created_at=row["created_at"],
    )
