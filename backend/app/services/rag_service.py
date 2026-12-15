import json
from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException, status
from google.genai import types
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.schemas.auth import UserProfile
from app.schemas.chat import ChatResponse, MessageOut, SourceCitation
from app.services.gemini_client import execute_with_gemini_failover
from app.services.retrieval_service import retrieve_relevant_chunks
from app.utils.audit import record_audit_log

settings = get_settings()

SYSTEM_PROMPT = """You are Z-Brain, an enterprise AI business knowledge assistant for Z-Tech Solutions Pvt. Ltd.
Follow these strict rules:
1. Answer ONLY using the provided company document excerpts below.
2. Never invent, extrapolate, or assume company policies, numbers, dates, or procedures not explicitly stated in the excerpts.
3. If the excerpts do not contain enough information to answer the question, clearly state:
   "I could not find this information in the available authorized company documents."
4. When information comes from multiple documents, clearly distinguish which document states which fact.
5. Cite the document title and page number/section inline when helpful, and keep your answer concise, accurate, and well-structured.
"""


def answer_question(
    db: Session,
    user: UserProfile,
    question: str,
    *,
    conversation_id: Optional[UUID] = None,
    department_id: Optional[UUID] = None,
) -> ChatResponse:
    conv_id = _ensure_conversation(db, user, conversation_id, title_hint=question[:80])
    history_text = _load_recent_history(db, conv_id)

    # Save user message
    user_msg_row = (
        db.execute(
            text(
                """
                INSERT INTO public.messages (conversation_id, role, content, source_references)
                VALUES (:conv_id, 'user', :content, '[]'::jsonb)
                RETURNING id, conversation_id, role, content, source_references, created_at
                """
            ),
            {"conv_id": str(conv_id), "content": question.strip()},
        )
        .mappings()
        .one()
    )

    chunks = retrieve_relevant_chunks(
        db,
        user,
        question,
        top_k=8,
        department_id=department_id,
        match_threshold=0.25,
    )

    if not chunks:
        answer_text = (
            "I could not find this information in the available authorized company documents."
        )
        unique_citations: List[SourceCitation] = []
    else:
        context_blocks = []
        for idx, c in enumerate(chunks, start=1):
            loc_parts = [f"Document: {c.title}"]
            if c.file_name:
                loc_parts.append(f"File: {c.file_name}")
            if c.page_number:
                loc_parts.append(f"Page: {c.page_number}")
            if c.section_name:
                loc_parts.append(f"Section: {c.section_name}")
            header = " | ".join(loc_parts)
            context_blocks.append(f"[Excerpt {idx}] ({header})\n{c.excerpt}")

        prompt_parts = [
            "Authorized Company Document Excerpts:\n" + "\n\n---\n\n".join(context_blocks),
        ]
        if history_text:
            prompt_parts.append(f"Recent Conversation Context:\n{history_text}")
        prompt_parts.append(f"Employee Question:\n{question.strip()}")

        resp = generate_grounded_answer("\n\n".join(prompt_parts))
        answer_text = (resp.text or "").strip() or (
            "I could not find this information in the available authorized company documents."
        )

        # Deduplicate citations by (document_id, page_number) while keeping excerpt snippet
        seen = set()
        unique_citations = []
        for c in chunks:
            key = (str(c.document_id), c.page_number)
            if key not in seen:
                seen.add(key)
                unique_citations.append(
                    SourceCitation(
                        document_id=c.document_id,
                        title=c.title,
                        file_name=c.file_name,
                        department_code=c.department_code,
                        page_number=c.page_number,
                        section_name=c.section_name,
                        chunk_id=c.chunk_id,
                        similarity=c.similarity,
                        excerpt=(c.excerpt[:220] + "...") if c.excerpt and len(c.excerpt) > 220 else c.excerpt,
                    )
                )

    citations_json = json.dumps([c.model_dump(mode="json") for c in unique_citations])
    assistant_msg_row = (
        db.execute(
            text(
                """
                INSERT INTO public.messages (conversation_id, role, content, source_references)
                VALUES (:conv_id, 'assistant', :content, CAST(:refs AS jsonb))
                RETURNING id, conversation_id, role, content, source_references, created_at
                """
            ),
            {"conv_id": str(conv_id), "content": answer_text, "refs": citations_json},
        )
        .mappings()
        .one()
    )

    db.execute(
        text("UPDATE public.conversations SET updated_at = now() WHERE id = :conv_id"),
        {"conv_id": str(conv_id)},
    )
    db.commit()

    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="rag_query",
        resource_type="conversation",
        resource_id=conv_id,
        details={"question_length": len(question), "sources_count": len(unique_citations)},
    )

    return ChatResponse(
        conversation_id=conv_id,
        answer=answer_text,
        sources=unique_citations,
        user_message=_row_to_message(user_msg_row),
        assistant_message=_row_to_message(assistant_msg_row),
    )


def generate_grounded_answer(contents: str):
    return execute_with_gemini_failover(
        lambda client: client.models.generate_content(
            model=settings.CHAT_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.1,
            ),
        )
    )


def _ensure_conversation(
    db: Session,
    user: UserProfile,
    conversation_id: Optional[UUID],
    *,
    title_hint: str,
) -> UUID:
    if conversation_id:
        row = (
            db.execute(
                text(
                    """
                    SELECT id FROM public.conversations
                    WHERE id = :cid AND organization_id = :org_id AND user_id = :uid
                    """
                ),
                {
                    "cid": str(conversation_id),
                    "org_id": str(user.organization_id),
                    "uid": str(user.id),
                },
            )
            .first()
        )
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
        return conversation_id

    row = (
        db.execute(
            text(
                """
                INSERT INTO public.conversations (organization_id, user_id, title)
                VALUES (:org_id, :uid, :title)
                RETURNING id
                """
            ),
            {
                "org_id": str(user.organization_id),
                "uid": str(user.id),
                "title": title_hint.strip() or "New Conversation",
            },
        )
        .one()
    )
    db.commit()
    return UUID(str(row[0]))


def _load_recent_history(db: Session, conversation_id: UUID, limit: int = 6) -> str:
    rows = (
        db.execute(
            text(
                """
                SELECT role, content
                FROM public.messages
                WHERE conversation_id = :conv_id
                ORDER BY created_at DESC
                LIMIT :lim
                """
            ),
            {"conv_id": str(conversation_id), "lim": limit},
        )
        .mappings()
        .all()
    )
    if not rows:
        return ""
    ordered = list(reversed(rows))
    return "\n".join(f"{r['role'].capitalize()}: {r['content']}" for r in ordered)


def _row_to_message(row) -> MessageOut:
    refs = [SourceCitation(**item) for item in (row["source_references"] or [])]
    return MessageOut(
        id=UUID(str(row["id"])),
        conversation_id=UUID(str(row["conversation_id"])),
        role=row["role"],
        content=row["content"],
        source_references=refs,
        created_at=row["created_at"],
    )
