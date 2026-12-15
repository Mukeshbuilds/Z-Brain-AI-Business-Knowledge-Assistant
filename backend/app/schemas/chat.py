from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SourceCitation(BaseModel):
    document_id: UUID
    title: str
    file_name: Optional[str] = None
    department_code: Optional[str] = None
    page_number: Optional[int] = None
    section_name: Optional[str] = None
    chunk_id: UUID
    similarity: Optional[float] = None
    excerpt: Optional[str] = None


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[UUID] = None
    department_id: Optional[UUID] = None


class MessageOut(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    source_references: List[SourceCitation] = []
    created_at: datetime


class ChatResponse(BaseModel):
    conversation_id: UUID
    answer: str
    sources: List[SourceCitation] = []
    user_message: MessageOut
    assistant_message: MessageOut


class ConversationSummary(BaseModel):
    id: UUID
    title: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ConversationDetail(ConversationSummary):
    messages: List[MessageOut] = []
