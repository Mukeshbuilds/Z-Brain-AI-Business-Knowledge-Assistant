import hashlib
import logging
from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.auth import UserProfile
from app.services.chunking_service import chunk_segments
from app.services.embedding_service import embed_texts
from app.services.extraction_service import extract_document
from app.services.storage_service import delete_from_storage, download_from_storage

logger = logging.getLogger(__name__)


def _vector_literal(vec: List[float]) -> str:
    return "[" + ",".join(f"{x:.8f}" for x in vec) + "]"


def can_user_access_document(db: Session, user: UserProfile, document_id: UUID) -> bool:
    row = (
        db.execute(
            text(
                """
                SELECT 1
                FROM public.documents d
                WHERE d.id = :doc_id
                  AND d.organization_id = :org_id
                  AND (
                    :role = 'organization_admin'
                    OR d.access_scope = 'organization'
                    OR (d.access_scope = 'department' AND d.department_id IS NOT DISTINCT FROM :dept_id)
                    OR (
                      d.access_scope = 'restricted'
                      AND EXISTS (
                        SELECT 1 FROM public.document_permissions p
                        WHERE p.document_id = d.id
                          AND p.organization_id = :org_id
                          AND (
                            p.user_id = :uid
                            OR (p.user_id IS NULL AND p.department_id IS NOT DISTINCT FROM :dept_id)
                          )
                      )
                    )
                  )
                """
            ),
            {
                "doc_id": str(document_id),
                "org_id": str(user.organization_id),
                "role": user.role,
                "dept_id": str(user.department_id) if user.department_id else None,
                "uid": str(user.id),
            },
        )
        .first()
    )
    return row is not None


def can_user_manage_document(db: Session, user: UserProfile, doc_department_id: Optional[UUID]) -> bool:
    if user.role == "admin":
        return True
    if user.role == "department_admin" and user.department_id and doc_department_id == user.department_id:
        return True
    return False


def process_document_by_id(db: Session, document_id: UUID, *, force: bool = False) -> dict:
    doc = (
        db.execute(
            text(
                """
                SELECT id, organization_id, department_id, title, file_name, file_type,
                       storage_path, processing_status
                FROM public.documents
                WHERE id = :doc_id
                """
            ),
            {"doc_id": str(document_id)},
        )
        .mappings()
        .first()
    )

    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    if doc["processing_status"] == "ready" and not force:
        existing_count = db.execute(
            text("SELECT count(*) FROM public.document_chunks WHERE document_id = :doc_id"),
            {"doc_id": str(document_id)},
        ).scalar_one()
        if existing_count > 0:
            return {"document_id": str(document_id), "status": "ready", "chunks": existing_count, "skipped": True}

    if doc["processing_status"] == "processing" and not force:
        return {"document_id": str(document_id), "status": "processing", "chunks": 0, "skipped": True}

    db.execute(
        text("UPDATE public.documents SET processing_status = 'processing' WHERE id = :doc_id"),
        {"doc_id": str(document_id)},
    )
    db.commit()

    try:
        raw_bytes = download_from_storage(doc["storage_path"])
        segments = extract_document(raw_bytes, doc["file_type"])
        chunks = chunk_segments(segments)
        if not chunks:
            raise ValueError("No extractable text found in document")

        embeddings = embed_texts([c.content for c in chunks])
        if len(embeddings) != len(chunks):
            raise RuntimeError("Embedding count mismatch")

        # Replace existing chunks atomically
        db.execute(
            text("DELETE FROM public.document_chunks WHERE document_id = :doc_id"),
            {"doc_id": str(document_id)},
        )

        for chunk, vec in zip(chunks, embeddings):
            db.execute(
                text(
                    """
                    INSERT INTO public.document_chunks
                        (document_id, organization_id, department_id, chunk_index, content,
                         page_number, section_name, embedding)
                    VALUES
                        (:doc_id, :org_id, :dept_id, :chunk_index, :content,
                         :page_number, :section_name, CAST(:embedding AS extensions.vector))
                    """
                ),
                {
                    "doc_id": str(document_id),
                    "org_id": str(doc["organization_id"]),
                    "dept_id": str(doc["department_id"]) if doc["department_id"] else None,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "page_number": chunk.page_number,
                    "section_name": chunk.section_name,
                    "embedding": _vector_literal(vec),
                },
            )

        db.execute(
            text("UPDATE public.documents SET processing_status = 'ready' WHERE id = :doc_id"),
            {"doc_id": str(document_id)},
        )
        db.commit()
        return {"document_id": str(document_id), "status": "ready", "chunks": len(chunks), "skipped": False}

    except Exception as exc:
        logger.exception("Failed processing document %s: %s", document_id, exc)
        db.rollback()
        db.execute(
            text("UPDATE public.documents SET processing_status = 'failed' WHERE id = :doc_id"),
            {"doc_id": str(document_id)},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document processing failed: {exc}",
        ) from exc


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_delete_document(db: Session, document_id: UUID, storage_path: str) -> None:
    try:
        delete_from_storage(storage_path)
    except Exception as exc:
        logger.warning("Storage delete warning for %s: %s", storage_path, exc)

    db.execute(
        text("DELETE FROM public.documents WHERE id = :doc_id"),
        {"doc_id": str(document_id)},
    )
    db.commit()
