from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.auth import UserRole


class DepartmentOut(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    code: str
    description: Optional[str] = None
    document_count: int = 0
    created_at: datetime


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str = Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9_]+$")
    description: Optional[str] = None


class OrganizationOut(BaseModel):
    id: UUID
    name: str
    slug: str
    description: Optional[str] = None
    created_at: datetime


class OrganizationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None


class UserRoleUpdate(BaseModel):
    role: UserRole
    department_id: Optional[UUID] = None


class AuditLogOut(BaseModel):
    id: UUID
    organization_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    action: str
    resource_type: str
    resource_id: Optional[UUID] = None
    details: Dict[str, Any] = {}
    created_at: datetime


class DashboardStats(BaseModel):
    total_documents: int
    processed_documents: int
    pending_documents: int
    failed_documents: int
    total_chunks: int
    common_documents_count: int = 0
    total_conversations: int
    department_stats: List[Dict[str, Any]]
    recent_documents: List[Dict[str, Any]] = []
    recent_activity: List[AuditLogOut]
    recent_conversations: List[Dict[str, Any]]


class EmployeeDashboardStats(BaseModel):
    accessible_documents: int
    common_documents: int
    department_documents: int
    total_conversations: int
    recent_conversations: List[Dict[str, Any]]
    recent_documents: List[Dict[str, Any]]
