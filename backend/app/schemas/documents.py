from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

AccessScope = Literal["organization", "department", "restricted"]
ProcessingStatus = Literal["pending", "processing", "ready", "failed"]
AccessLevel = Literal["view", "download", "manage"]


class DocumentOut(BaseModel):
    id: UUID
    organization_id: UUID
    department_id: Optional[UUID] = None
    department_name: Optional[str] = None
    department_code: Optional[str] = None
    title: str
    description: Optional[str] = None
    file_name: str
    file_type: str
    storage_bucket: str
    storage_path: str
    file_size: Optional[int] = None
    file_hash: Optional[str] = None
    uploaded_by: Optional[UUID] = None
    access_scope: AccessScope
    processing_status: ProcessingStatus
    chunk_count: int = 0
    created_at: datetime
    updated_at: datetime


class DocumentUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    department_id: Optional[UUID] = None
    access_scope: Optional[AccessScope] = None


class DocumentPermissionCreate(BaseModel):
    department_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    access_level: AccessLevel = "view"


class DocumentPermissionOut(BaseModel):
    id: UUID
    document_id: UUID
    organization_id: UUID
    department_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    access_level: AccessLevel
    created_at: datetime
