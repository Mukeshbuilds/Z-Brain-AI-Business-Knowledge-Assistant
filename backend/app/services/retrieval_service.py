from typing import List, Optional
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.auth import UserProfile
from app.schemas.chat import SourceCitation
from app.services.embedding_service import embed_query


def _vector_literal(vec: List[float]) -> str:
    return "[" + ",".join(f"{x:.8f}" for x in vec) + "]"


def retrieve_relevant_chunks(
    db: Session,
    user: UserProfile,
    query: str,
    *,
    top_k: int = 8,
    department_id: Optional[UUID] = None,
    match_threshold: float = 0.25,
) -> List[SourceCitation]:
    query_vec = embed_query(query)
    vec_str = _vector_literal(query_vec)

    rows = (
        db.execute(
            text(
                """
                SELECT
                    c.id AS chunk_id,
                    c.document_id,
                    d.title,
                    d.file_name,
                    dept.code AS department_code,
                    c.page_number,
                    c.section_name,
                    c.content,
                    (1 - (c.embedding <=> CAST(:qvec AS extensions.vector)))::double precision AS similarity
                FROM public.document_chunks c
                JOIN public.documents d ON d.id = c.document_id
                LEFT JOIN public.departments dept ON dept.id = d.department_id
                WHERE c.embedding IS NOT NULL
                  AND d.organization_id = :org_id
                  AND d.processing_status = 'ready'
                  AND (:filter_dept_id IS NULL OR d.department_id = :filter_dept_id)
                  AND (
                    :role = 'organization_admin'
                    OR d.access_scope = 'organization'
                    OR (d.access_scope = 'department' AND d.department_id IS NOT DISTINCT FROM :user_dept_id)
                    OR (
                      d.access_scope = 'restricted'
                      AND EXISTS (
                        SELECT 1
                        FROM public.document_permissions perm
                        WHERE perm.document_id = d.id
                          AND perm.organization_id = :org_id
                          AND (
                            perm.user_id = :uid
                            OR (perm.user_id IS NULL AND perm.department_id IS NOT DISTINCT FROM :user_dept_id)
                          )
                      )
                    )
                  )
                  AND (c.embedding <=> CAST(:qvec AS extensions.vector)) < (1 - :threshold)
                ORDER BY c.embedding <=> CAST(:qvec AS extensions.vector)
                LIMIT :top_k
                """
            ),
            {
                "qvec": vec_str,
                "org_id": str(user.organization_id),
                "filter_dept_id": str(department_id) if department_id else None,
                "role": user.role,
                "user_dept_id": str(user.department_id) if user.department_id else None,
                "uid": str(user.id),
                "threshold": match_threshold,
                "top_k": min(max(top_k, 1), 20),
            },
        )
        .mappings()
        .all()
    )

    return [
        SourceCitation(
            document_id=UUID(str(r["document_id"])),
            title=r["title"],
            file_name=r["file_name"],
            department_code=r["department_code"],
            page_number=r["page_number"],
            section_name=r["section_name"],
            chunk_id=UUID(str(r["chunk_id"])),
            similarity=round(float(r["similarity"]), 4),
            excerpt=r["content"],
        )
        for r in rows
    ]
