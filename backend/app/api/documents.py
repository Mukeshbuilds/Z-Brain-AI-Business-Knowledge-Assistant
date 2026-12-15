import re
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies.auth import AuthContext, get_current_user, require_org_admin
from app.schemas.documents import (
    AccessScope,
    DocumentOut,
    DocumentPermissionCreate,
    DocumentPermissionOut,
    DocumentUpdateRequest,
)
from app.services.document_service import (
    can_user_access_document,
    compute_sha256,
    process_document_by_id,
    safe_delete_document,
)
from app.services.storage_service import upload_to_storage
from app.utils.audit import record_audit_log

router = APIRouter(prefix="/api/documents", tags=["documents"])
settings = get_settings()

ALLOWED_EXTENSIONS = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def _row_to_doc(r) -> DocumentOut:
    return DocumentOut(
        id=UUID(str(r["id"])),
        organization_id=UUID(str(r["organization_id"])),
        department_id=UUID(str(r["department_id"])) if r["department_id"] else None,
        department_name=r["department_name"],
        department_code=r["department_code"],
        title=r["title"],
        description=r["description"],
        file_name=r["file_name"],
        file_type=r["file_type"],
        storage_bucket=r["storage_bucket"],
        storage_path=r["storage_path"],
        file_size=r["file_size"],
        file_hash=r["file_hash"],
        uploaded_by=UUID(str(r["uploaded_by"])) if r["uploaded_by"] else None,
        access_scope=r["access_scope"],
        processing_status=r["processing_status"],
        chunk_count=int(r["chunk_count"] or 0),
        created_at=r["created_at"],
        updated_at=r["updated_at"],
    )


@router.get("", response_model=List[DocumentOut])
def list_documents(
    department_id: Optional[UUID] = None,
    common_only: bool = False,
    status_filter: Optional[str] = None,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    u = ctx.user
    rows = (
        db.execute(
            text(
                """
                SELECT
                    d.*,
                    dept.name AS department_name,
                    dept.code AS department_code,
                    (SELECT count(*) FROM public.document_chunks c WHERE c.document_id = d.id) AS chunk_count
                FROM public.documents d
                LEFT JOIN public.departments dept ON dept.id = d.department_id
                WHERE d.organization_id = :org_id
                  AND (:common_only = false OR (d.access_scope = 'organization' AND d.department_id IS NULL))
                  AND (:filter_dept IS NULL OR d.department_id = :filter_dept)
                  AND (:filter_status IS NULL OR d.processing_status = :filter_status)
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
                ORDER BY d.created_at DESC
                """
            ),
            {
                "org_id": str(u.organization_id),
                "common_only": common_only,
                "filter_dept": str(department_id) if department_id else None,
                "filter_status": status_filter,
                "role": u.role,
                "user_dept": str(u.department_id) if u.department_id else None,
                "uid": str(u.id),
            },
        )
        .mappings()
        .all()
    )
    return [_row_to_doc(r) for r in rows]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: UUID,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not can_user_access_document(db, ctx.user, document_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    row = (
        db.execute(
            text(
                """
                SELECT
                    d.*,
                    dept.name AS department_name,
                    dept.code AS department_code,
                    (SELECT count(*) FROM public.document_chunks c WHERE c.document_id = d.id) AS chunk_count
                FROM public.documents d
                LEFT JOIN public.departments dept ON dept.id = d.department_id
                WHERE d.id = :doc_id AND d.organization_id = :org_id
                """
            ),
            {"doc_id": str(document_id), "org_id": str(ctx.user.organization_id)},
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return _row_to_doc(row)


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    department_id: Optional[UUID] = Form(None),
    access_scope: Optional[AccessScope] = Form(None),
    description: Optional[str] = Form(None),
    auto_process: bool = Form(True),
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    u = ctx.user
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Filename is required")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, DOCX, and XLSX files are supported",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if not content or len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File must be non-empty and at most {settings.MAX_UPLOAD_SIZE_MB} MB",
        )

    # All Departments (department_id is None) => organization-wide common document
    # Specific Department => department-only document
    effective_dept_id = department_id
    effective_scope: AccessScope = (
        access_scope
        if access_scope
        else ("department" if effective_dept_id else "organization")
    )
    if effective_dept_id is None:
        effective_scope = "organization"

    dept_code = "COMMON"
    if effective_dept_id:
        dept_row = (
            db.execute(
                text("SELECT id, code FROM public.departments WHERE id = :did AND organization_id = :oid"),
                {"did": str(effective_dept_id), "oid": str(u.organization_id)},
            )
            .mappings()
            .first()
        )
        if not dept_row:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid department")
        dept_code = dept_row["code"]

    file_hash = compute_sha256(content)
    dup = db.execute(
        text("SELECT id FROM public.documents WHERE organization_id = :oid AND file_hash = :fh"),
        {"oid": str(u.organization_id), "fh": file_hash},
    ).first()
    if dup:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An identical document has already been uploaded to this organization",
        )

    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", file.filename)
    storage_path = f"{u.organization_id}/{dept_code}/{safe_name}"

    existing_path = db.execute(
        text("SELECT id FROM public.documents WHERE organization_id = :oid AND storage_path = :sp"),
        {"oid": str(u.organization_id), "sp": storage_path},
    ).first()
    if existing_path:
        storage_path = f"{u.organization_id}/{dept_code}/{file_hash[:8]}_{safe_name}"

    upload_to_storage(storage_path, content, ALLOWED_EXTENSIONS[ext])

    try:
        inserted = (
            db.execute(
                text(
                    """
                    INSERT INTO public.documents
                        (organization_id, department_id, title, description, file_name, file_type,
                         storage_bucket, storage_path, file_size, file_hash, uploaded_by,
                         access_scope, processing_status)
                    VALUES
                        (:oid, :did, :title, :desc, :fname, :ftype,
                         'company-documents', :spath, :fsize, :fhash, :uid,
                         :scope, 'pending')
                    RETURNING id
                    """
                ),
                {
                    "oid": str(u.organization_id),
                    "did": str(effective_dept_id) if effective_dept_id else None,
                    "title": title.strip(),
                    "desc": description.strip() if description else None,
                    "fname": safe_name,
                    "ftype": ext,
                    "spath": storage_path,
                    "fsize": len(content),
                    "fhash": file_hash,
                    "uid": str(u.id),
                    "scope": effective_scope,
                },
            )
            .one()
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc

    doc_id = UUID(str(inserted[0]))
    record_audit_log(
        db,
        organization_id=u.organization_id,
        user_id=u.id,
        action="document_uploaded",
        resource_type="document",
        resource_id=doc_id,
        details={"file_name": safe_name, "department_code": dept_code},
    )

    if auto_process:
        try:
            process_document_by_id(db, doc_id)
        except Exception:
            pass

    return get_document(doc_id, ctx, db)


@router.post("/{document_id}/process")
def process_document(
    document_id: UUID,
    force: bool = False,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    doc = (
        db.execute(
            text("SELECT id, organization_id FROM public.documents WHERE id = :id"),
            {"id": str(document_id)},
        )
        .mappings()
        .first()
    )
    if not doc or str(doc["organization_id"]) != str(ctx.user.organization_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    result = process_document_by_id(db, document_id, force=force)
    record_audit_log(
        db,
        organization_id=ctx.user.organization_id,
        user_id=ctx.user.id,
        action="document_processed",
        resource_type="document",
        resource_id=document_id,
        details=result,
    )
    return result


@router.patch("/{document_id}", response_model=DocumentOut)
def update_document(
    document_id: UUID,
    payload: DocumentUpdateRequest,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    doc = (
        db.execute(
            text("SELECT id, organization_id FROM public.documents WHERE id = :id"),
            {"id": str(document_id)},
        )
        .mappings()
        .first()
    )
    if not doc or str(doc["organization_id"]) != str(ctx.user.organization_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    updates = []
    params = {"id": str(document_id)}
    if payload.title is not None:
        updates.append("title = :title")
        params["title"] = payload.title.strip()
    if payload.description is not None:
        updates.append("description = :desc")
        params["desc"] = payload.description
    if payload.department_id is not None:
        updates.append("department_id = :dept_id")
        params["dept_id"] = str(payload.department_id)
    if payload.access_scope is not None:
        updates.append("access_scope = :scope")
        params["scope"] = payload.access_scope

    if updates:
        db.execute(text(f"UPDATE public.documents SET {', '.join(updates)} WHERE id = :id"), params)
        db.commit()

    return get_document(document_id, ctx, db)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: UUID,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    doc = (
        db.execute(
            text("SELECT id, organization_id, storage_path, title FROM public.documents WHERE id = :id"),
            {"id": str(document_id)},
        )
        .mappings()
        .first()
    )
    if not doc or str(doc["organization_id"]) != str(ctx.user.organization_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    safe_delete_document(db, document_id, doc["storage_path"])
    record_audit_log(
        db,
        organization_id=ctx.user.organization_id,
        user_id=ctx.user.id,
        action="document_deleted",
        resource_type="document",
        resource_id=document_id,
        details={"title": doc["title"]},
    )


@router.get("/{document_id}/permissions", response_model=List[DocumentPermissionOut])
def list_document_permissions(
    document_id: UUID,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    rows = (
        db.execute(
            text(
                """
                SELECT id, document_id, organization_id, department_id, user_id, access_level, created_at
                FROM public.document_permissions
                WHERE document_id = :doc_id AND organization_id = :org_id
                ORDER BY created_at DESC
                """
            ),
            {"doc_id": str(document_id), "org_id": str(ctx.user.organization_id)},
        )
        .mappings()
        .all()
    )
    return [
        DocumentPermissionOut(
            id=UUID(str(r["id"])),
            document_id=UUID(str(r["document_id"])),
            organization_id=UUID(str(r["organization_id"])),
            department_id=UUID(str(r["department_id"])) if r["department_id"] else None,
            user_id=UUID(str(r["user_id"])) if r["user_id"] else None,
            access_level=r["access_level"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.post("/{document_id}/permissions", response_model=DocumentPermissionOut, status_code=status.HTTP_201_CREATED)
def add_document_permission(
    document_id: UUID,
    payload: DocumentPermissionCreate,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    if not payload.department_id and not payload.user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Either department_id or user_id is required")

    row = (
        db.execute(
            text(
                """
                INSERT INTO public.document_permissions
                    (document_id, organization_id, department_id, user_id, access_level)
                VALUES
                    (:doc_id, :org_id, :dept_id, :uid, :level)
                RETURNING id, document_id, organization_id, department_id, user_id, access_level, created_at
                """
            ),
            {
                "doc_id": str(document_id),
                "org_id": str(ctx.user.organization_id),
                "dept_id": str(payload.department_id) if payload.department_id else None,
                "uid": str(payload.user_id) if payload.user_id else None,
                "level": payload.access_level,
            },
        )
        .mappings()
        .one()
    )
    db.commit()
    return DocumentPermissionOut(
        id=UUID(str(row["id"])),
        document_id=UUID(str(row["document_id"])),
        organization_id=UUID(str(row["organization_id"])),
        department_id=UUID(str(row["department_id"])) if row["department_id"] else None,
        user_id=UUID(str(row["user_id"])) if row["user_id"] else None,
        access_level=row["access_level"],
        created_at=row["created_at"],
    )


@router.delete("/{document_id}/permissions/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_document_permission(
    document_id: UUID,
    permission_id: UUID,
    ctx: AuthContext = Depends(require_org_admin),
    db: Session = Depends(get_db),
):
    db.execute(
        text(
            """
            DELETE FROM public.document_permissions
            WHERE id = :pid AND document_id = :doc_id AND organization_id = :org_id
            """
        ),
        {
            "pid": str(permission_id),
            "doc_id": str(document_id),
            "org_id": str(ctx.user.organization_id),
        },
    )
    db.commit()
