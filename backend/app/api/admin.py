from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import AuthContext, get_current_user, require_org_admin
from app.schemas.admin import (
    AuditLogOut,
    DashboardStats,
    EmployeeDashboardStats,
    OrganizationOut,
    OrganizationUpdate,
    UserRoleUpdate,
)
from app.schemas.auth import UserProfile
from app.utils.audit import record_audit_log

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    u = ctx.user
    doc_counts = (
        db.execute(
            text(
                """
                SELECT
                    count(*) AS total,
                    count(*) FILTER (WHERE processing_status = 'ready') AS ready,
                    count(*) FILTER (WHERE processing_status = 'pending') AS pending,
                    count(*) FILTER (WHERE processing_status = 'failed') AS failed,
                    count(*) FILTER (WHERE access_scope = 'organization' AND department_id IS NULL) AS common_count
                FROM public.documents d
                WHERE d.organization_id = :org_id
                """
            ),
            {"org_id": str(u.organization_id)},
        )
        .mappings()
        .one()
    )

    chunk_count = db.execute(
        text("SELECT count(*) FROM public.document_chunks WHERE organization_id = :org_id"),
        {"org_id": str(u.organization_id)},
    ).scalar_one()

    conv_count = db.execute(
        text("SELECT count(*) FROM public.conversations WHERE organization_id = :org_id"),
        {"org_id": str(u.organization_id)},
    ).scalar_one()

    dept_stats = (
        db.execute(
            text(
                """
                SELECT dept.id, dept.name, dept.code,
                       count(d.id) AS total_documents,
                       count(d.id) FILTER (WHERE d.processing_status = 'ready') AS ready_documents
                FROM public.departments dept
                LEFT JOIN public.documents d ON d.department_id = dept.id
                WHERE dept.organization_id = :org_id
                GROUP BY dept.id, dept.name, dept.code
                ORDER BY dept.name ASC
                """
            ),
            {"org_id": str(u.organization_id)},
        )
        .mappings()
        .all()
    )

    recent_docs = (
        db.execute(
            text(
                """
                SELECT d.id, d.title, d.file_name, d.processing_status, d.access_scope,
                       d.created_at, dept.code AS department_code, dept.name AS department_name
                FROM public.documents d
                LEFT JOIN public.departments dept ON dept.id = d.department_id
                WHERE d.organization_id = :org_id
                ORDER BY d.created_at DESC
                LIMIT 6
                """
            ),
            {"org_id": str(u.organization_id)},
        )
        .mappings()
        .all()
    )

    recent_convs = (
        db.execute(
            text(
                """
                SELECT id, title, updated_at
                FROM public.conversations
                WHERE organization_id = :org_id AND user_id = :uid
                ORDER BY updated_at DESC
                LIMIT 5
                """
            ),
            {"org_id": str(u.organization_id), "uid": str(u.id)},
        )
        .mappings()
        .all()
    )

    log_rows = (
        db.execute(
            text(
                """
                SELECT id, organization_id, user_id, action, resource_type, resource_id, details, created_at
                FROM public.audit_logs
                WHERE organization_id = :org_id
                ORDER BY created_at DESC
                LIMIT 10
                """
            ),
            {"org_id": str(u.organization_id)},
        )
        .mappings()
        .all()
    )
    recent_logs = [
        AuditLogOut(
            id=UUID(str(r["id"])),
            organization_id=UUID(str(r["organization_id"])) if r["organization_id"] else None,
            user_id=UUID(str(r["user_id"])) if r["user_id"] else None,
            action=r["action"],
            resource_type=r["resource_type"],
            resource_id=UUID(str(r["resource_id"])) if r["resource_id"] else None,
            details=r["details"] or {},
            created_at=r["created_at"],
        )
        for r in log_rows
    ]

    return DashboardStats(
        total_documents=int(doc_counts["total"]),
        processed_documents=int(doc_counts["ready"]),
        pending_documents=int(doc_counts["pending"]),
        failed_documents=int(doc_counts["failed"]),
        total_chunks=int(chunk_count),
        common_documents_count=int(doc_counts["common_count"]),
        total_conversations=int(conv_count),
        department_stats=[
            {
                "id": str(r["id"]),
                "name": r["name"],
                "code": r["code"],
                "total_documents": int(r["total_documents"]),
                "ready_documents": int(r["ready_documents"]),
            }
            for r in dept_stats
        ],
        recent_documents=[
            {
                "id": str(r["id"]),
                "title": r["title"],
                "file_name": r["file_name"],
                "processing_status": r["processing_status"],
                "access_scope": r["access_scope"],
                "department_code": r["department_code"] or "COMMON",
                "department_name": r["department_name"] or "All Departments",
                "created_at": r["created_at"].isoformat(),
            }
            for r in recent_docs
        ],
        recent_activity=recent_logs,
        recent_conversations=[
            {"id": str(r["id"]), "title": r["title"], "updated_at": r["updated_at"].isoformat()}
            for r in recent_convs
        ],
    )


@router.get("/employee-dashboard", response_model=EmployeeDashboardStats)
def get_employee_dashboard(
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    u = ctx.user
    counts = (
        db.execute(
            text(
                """
                SELECT
                    count(*) AS accessible,
                    count(*) FILTER (WHERE d.access_scope = 'organization') AS common_docs,
                    count(*) FILTER (WHERE d.access_scope = 'department' AND d.department_id IS NOT DISTINCT FROM :user_dept) AS dept_docs
                FROM public.documents d
                WHERE d.organization_id = :org_id
                  AND (
                    :role = 'organization_admin'
                    OR d.access_scope = 'organization'
                    OR (d.access_scope = 'department' AND d.department_id IS NOT DISTINCT FROM :user_dept)
                    OR (
                      d.access_scope = 'restricted'
                      AND EXISTS (
                        SELECT 1 FROM public.document_permissions perm
                        WHERE perm.document_id = d.id
                          AND perm.organization_id = :org_id
                          AND (
                            perm.user_id = :uid
                            OR (perm.user_id IS NULL AND perm.department_id IS NOT DISTINCT FROM :user_dept)
                          )
                      )
                    )
                  )
                """
            ),
            {
                "org_id": str(u.organization_id),
                "role": u.role,
                "user_dept": str(u.department_id) if u.department_id else None,
                "uid": str(u.id),
            },
        )
        .mappings()
        .one()
    )

    conv_count = db.execute(
        text("SELECT count(*) FROM public.conversations WHERE organization_id = :org_id AND user_id = :uid"),
        {"org_id": str(u.organization_id), "uid": str(u.id)},
    ).scalar_one()

    recent_convs = (
        db.execute(
            text(
                """
                SELECT id, title, updated_at
                FROM public.conversations
                WHERE organization_id = :org_id AND user_id = :uid
                ORDER BY updated_at DESC
                LIMIT 5
                """
            ),
            {"org_id": str(u.organization_id), "uid": str(u.id)},
        )
        .mappings()
        .all()
    )

    recent_docs = (
        db.execute(
            text(
                """
                SELECT d.id, d.title, d.file_name, d.access_scope, d.processing_status,
                       dept.code AS department_code, dept.name AS department_name, d.created_at
                FROM public.documents d
                LEFT JOIN public.departments dept ON dept.id = d.department_id
                WHERE d.organization_id = :org_id
                  AND (
                    :role = 'organization_admin'
                    OR d.access_scope = 'organization'
                    OR (d.access_scope = 'department' AND d.department_id IS NOT DISTINCT FROM :user_dept)
                  )
                ORDER BY d.created_at DESC
                LIMIT 6
                """
            ),
            {
                "org_id": str(u.organization_id),
                "role": u.role,
                "user_dept": str(u.department_id) if u.department_id else None,
            },
        )
        .mappings()
        .all()
    )

    return EmployeeDashboardStats(
        accessible_documents=int(counts["accessible"]),
        common_documents=int(counts["common_docs"]),
        department_documents=int(counts["dept_docs"]),
        total_conversations=int(conv_count),
        recent_conversations=[
            {"id": str(r["id"]), "title": r["title"], "updated_at": r["updated_at"].isoformat()}
            for r in recent_convs
        ],
        recent_documents=[
            {
                "id": str(r["id"]),
                "title": r["title"],
                "file_name": r["file_name"],
                "access_scope": r["access_scope"],
                "processing_status": r["processing_status"],
                "department_code": r["department_code"] or "COMMON",
                "department_name": r["department_name"] or "All Departments",
                "created_at": r["created_at"].isoformat(),
            }
            for r in recent_docs
        ],
    )


@router.get("/organization", response_model=OrganizationOut)
def get_organization(
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.execute(
            text("SELECT id, name, slug, description, created_at FROM public.organizations WHERE id = :oid"),
            {"oid": str(ctx.user.organization_id)},
        )
        .mappings()
        .one()
    )
    return OrganizationOut(
        id=UUID(str(row["id"])),
        name=row["name"],
        slug=row["slug"],
        description=row["description"],
        created_at=row["created_at"],
    )


@router.patch("/organization", response_model=OrganizationOut)
def update_organization(
    payload: OrganizationUpdate,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    updates = []
    params = {"oid": str(ctx.user.organization_id)}
    if payload.name is not None:
        updates.append("name = :name")
        params["name"] = payload.name.strip()
    if payload.description is not None:
        updates.append("description = :desc")
        params["desc"] = payload.description
    if updates:
        db.execute(text(f"UPDATE public.organizations SET {', '.join(updates)} WHERE id = :oid"), params)
        db.commit()
    return get_organization(ctx, db)


@router.get("/users", response_model=List[UserProfile])
def list_users(
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    rows = (
        db.execute(
            text(
                """
                SELECT p.id, p.organization_id, o.name AS organization_name,
                       p.department_id, d.name AS department_name, d.code AS department_code,
                       p.full_name, p.role, p.created_at
                FROM public.profiles p
                JOIN public.organizations o ON o.id = p.organization_id
                LEFT JOIN public.departments d ON d.id = p.department_id
                WHERE p.organization_id = :oid
                ORDER BY p.created_at DESC
                """
            ),
            {"oid": str(ctx.user.organization_id)},
        )
        .mappings()
        .all()
    )
    return [
        UserProfile(
            id=UUID(str(r["id"])),
            organization_id=UUID(str(r["organization_id"])),
            organization_name=r["organization_name"],
            department_id=UUID(str(r["department_id"])) if r["department_id"] else None,
            department_name=r["department_name"],
            department_code=r["department_code"],
            full_name=r["full_name"],
            role=r["role"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.patch("/users/{user_id}", response_model=UserProfile)
def update_user_role(
    user_id: UUID,
    payload: UserRoleUpdate,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    res = db.execute(
        text(
            """
            UPDATE public.profiles
            SET role = :role, department_id = :dept_id
            WHERE id = :uid AND organization_id = :oid
            """
        ),
        {
            "role": payload.role,
            "dept_id": str(payload.department_id) if payload.department_id else None,
            "uid": str(user_id),
            "oid": str(ctx.user.organization_id),
        },
    )
    db.commit()
    if res.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    record_audit_log(
        db,
        organization_id=ctx.user.organization_id,
        user_id=ctx.user.id,
        action="user_role_updated",
        resource_type="profile",
        resource_id=user_id,
        details={"role": payload.role},
    )
    users = list_users(ctx, db)
    for u in users:
        if u.id == user_id:
            return u
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    limit: int = 50,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    rows = (
        db.execute(
            text(
                """
                SELECT id, organization_id, user_id, action, resource_type, resource_id, details, created_at
                FROM public.audit_logs
                WHERE organization_id = :oid
                ORDER BY created_at DESC
                LIMIT :lim
                """
            ),
            {"oid": str(ctx.user.organization_id), "lim": min(max(limit, 1), 200)},
        )
        .mappings()
        .all()
    )
    return [
        AuditLogOut(
            id=UUID(str(r["id"])),
            organization_id=UUID(str(r["organization_id"])) if r["organization_id"] else None,
            user_id=UUID(str(r["user_id"])) if r["user_id"] else None,
            action=r["action"],
            resource_type=r["resource_type"],
            resource_id=UUID(str(r["resource_id"])) if r["resource_id"] else None,
            details=r["details"] or {},
            created_at=r["created_at"],
        )
        for r in rows
    ]
