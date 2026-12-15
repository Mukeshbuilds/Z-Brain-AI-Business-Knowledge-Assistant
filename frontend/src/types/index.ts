export type UserRole = 'organization_admin' | 'employee';
export type AccountType = 'admin' | 'employee';
export type AccessScope = 'organization' | 'department' | 'restricted';
export type ProcessingStatus = 'pending' | 'processing' | 'ready' | 'failed';

export interface UserProfile {
  id: string;
  email?: string;
  organization_id: string;
  organization_name?: string;
  department_id?: string | null;
  department_name?: string | null;
  department_code?: string | null;
  full_name: string;
  job_title?: string | null;
  avatar_url?: string | null;
  role: UserRole;
  created_at?: string;
}

export interface AuthResponse {
  access_token: string;
  refresh_token?: string;
  token_type: string;
  user: UserProfile;
}

export interface RegisterResponse {
  access_token?: string | null;
  refresh_token?: string | null;
  token_type: string;
  user: UserProfile;
  email_confirmation_required: boolean;
  message: string;
}

export interface Department {
  id: string;
  organization_id: string;
  name: string;
  code: string;
  description?: string | null;
  document_count: number;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  organization_id: string;
  department_id?: string | null;
  department_name?: string | null;
  department_code?: string | null;
  title: string;
  description?: string | null;
  file_name: string;
  file_type: string;
  storage_bucket: string;
  storage_path: string;
  file_size?: number | null;
  file_hash?: string | null;
  uploaded_by?: string | null;
  access_scope: AccessScope;
  processing_status: ProcessingStatus;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface DocumentPermission {
  id: string;
  document_id: string;
  organization_id: string;
  department_id?: string | null;
  user_id?: string | null;
  access_level: 'view' | 'download' | 'manage';
  created_at: string;
}

export interface SourceCitation {
  document_id: string;
  title: string;
  file_name?: string | null;
  department_code?: string | null;
  page_number?: number | null;
  section_name?: string | null;
  chunk_id: string;
  similarity?: number | null;
  excerpt?: string | null;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  source_references: SourceCitation[];
  created_at: string;
}

export interface ConversationSummary {
  id: string;
  title?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail extends ConversationSummary {
  messages: ChatMessage[];
}

export interface ChatResponse {
  conversation_id: string;
  answer: string;
  sources: SourceCitation[];
  user_message: ChatMessage;
  assistant_message: ChatMessage;
}

export interface AuditLog {
  id: string;
  organization_id?: string | null;
  user_id?: string | null;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface DashboardStats {
  total_documents: number;
  processed_documents: number;
  pending_documents: number;
  failed_documents: number;
  total_chunks: number;
  common_documents_count: number;
  total_conversations: number;
  department_stats: Array<{
    id: string;
    name: string;
    code: string;
    total_documents: number;
    ready_documents: number;
  }>;
  recent_documents: Array<{
    id: string;
    title: string;
    file_name: string;
    processing_status: ProcessingStatus;
    access_scope: AccessScope;
    department_code: string;
    department_name: string;
    created_at: string;
  }>;
  recent_activity: AuditLog[];
  recent_conversations: Array<{
    id: string;
    title?: string | null;
    updated_at: string;
  }>;
}

export interface EmployeeDashboardStats {
  accessible_documents: number;
  common_documents: number;
  department_documents: number;
  total_conversations: number;
  recent_conversations: Array<{
    id: string;
    title?: string | null;
    updated_at: string;
  }>;
  recent_documents: Array<{
    id: string;
    title: string;
    file_name: string;
    access_scope: AccessScope;
    processing_status: ProcessingStatus;
    department_code: string;
    department_name: string;
    created_at: string;
  }>;
}
