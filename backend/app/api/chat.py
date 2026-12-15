from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import AuthContext, get_current_user
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationDetail,
    ConversationSummary,
    MessageOut,
    SourceCitation,
)
from app.services.rag_service import answer_question
from app.utils.rate_limit import rate_limit_chat

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/ask", response_model=ChatResponse, dependencies=[Depends(rate_limit_chat)])
def ask_question(
    payload: ChatRequest,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return answer_question(
        db,
        ctx.user,
        payload.question,
        conversation_id=payload.conversation_id,
        department_id=payload.department_id,
    )


@router.get("/conversations", response_model=List[ConversationSummary])
def list_conversations(
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.execute(
            text(
                """
                SELECT id, title, created_at, updated_at
                FROM public.conversations
                WHERE organization_id = :org_id AND user_id = :uid
                ORDER BY updated_at DESC
                LIMIT 50
                """
            ),
            {"org_id": str(ctx.user.organization_id), "uid": str(ctx.user.id)},
        )
        .mappings()
        .all()
    )
    return [
        ConversationSummary(
            id=UUID(str(r["id"])),
            title=r["title"],
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )
        for r in rows
    ]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: UUID,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.execute(
            text(
                """
                SELECT id, title, created_at, updated_at
                FROM public.conversations
                WHERE id = :cid AND organization_id = :org_id AND user_id = :uid
                """
            ),
            {
                "cid": str(conversation_id),
                "org_id": str(ctx.user.organization_id),
                "uid": str(ctx.user.id),
            },
        )
        .mappings()
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    msgs = (
        db.execute(
            text(
                """
                SELECT id, conversation_id, role, content, source_references, created_at
                FROM public.messages
                WHERE conversation_id = :cid
                ORDER BY created_at ASC
                """
            ),
            {"cid": str(conversation_id)},
        )
        .mappings()
        .all()
    )

    return ConversationDetail(
        id=UUID(str(conv["id"])),
        title=conv["title"],
        created_at=conv["created_at"],
        updated_at=conv["updated_at"],
        messages=[
            MessageOut(
                id=UUID(str(m["id"])),
                conversation_id=UUID(str(m["conversation_id"])),
                role=m["role"],
                content=m["content"],
                source_references=[SourceCitation(**s) for s in (m["source_references"] or [])],
                created_at=m["created_at"],
            )
            for m in msgs
        ],
    )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: UUID,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = db.execute(
        text(
            """
            DELETE FROM public.conversations
            WHERE id = :cid AND organization_id = :org_id AND user_id = :uid
            """
        ),
        {
            "cid": str(conversation_id),
            "org_id": str(ctx.user.organization_id),
            "uid": str(ctx.user.id),
        },
    )
    db.commit()
    if res.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
