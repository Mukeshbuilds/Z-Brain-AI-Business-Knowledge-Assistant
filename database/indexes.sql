-- Z-Brain indexes
-- HNSW on embeddings is deferred until real Gemini vectors exist.

-- Foreign keys
create index organizations_owner_user_id_idx
  on public.organizations (owner_user_id);

create index departments_organization_id_idx
  on public.departments (organization_id);

create index profiles_organization_id_idx
  on public.profiles (organization_id);

create index profiles_department_id_idx
  on public.profiles (department_id);

create index profiles_org_role_idx
  on public.profiles (organization_id, role);

create index documents_organization_id_idx
  on public.documents (organization_id);

create index documents_department_id_idx
  on public.documents (department_id);

create index documents_uploaded_by_idx
  on public.documents (uploaded_by);

create index documents_org_status_idx
  on public.documents (organization_id, processing_status);

create index documents_org_access_scope_idx
  on public.documents (organization_id, access_scope);

create index document_chunks_document_id_idx
  on public.document_chunks (document_id);

create index document_chunks_organization_id_idx
  on public.document_chunks (organization_id);

create index document_chunks_department_id_idx
  on public.document_chunks (department_id);

create index document_permissions_document_id_idx
  on public.document_permissions (document_id);

create index document_permissions_organization_id_idx
  on public.document_permissions (organization_id);

create index document_permissions_department_id_idx
  on public.document_permissions (department_id);

create index document_permissions_user_id_idx
  on public.document_permissions (user_id);

create unique index document_permissions_document_user_unique
  on public.document_permissions (document_id, user_id)
  where user_id is not null;

create unique index document_permissions_document_department_unique
  on public.document_permissions (document_id, department_id)
  where department_id is not null and user_id is null;

create index conversations_organization_id_idx
  on public.conversations (organization_id);

create index conversations_user_id_idx
  on public.conversations (user_id);

create index conversations_org_user_updated_idx
  on public.conversations (organization_id, user_id, updated_at desc);

create index messages_conversation_id_idx
  on public.messages (conversation_id);

create index messages_created_at_idx
  on public.messages (conversation_id, created_at);

create index messages_source_references_gin_idx
  on public.messages using gin (source_references);

create index audit_logs_organization_id_idx
  on public.audit_logs (organization_id);

create index audit_logs_user_id_idx
  on public.audit_logs (user_id);

create index audit_logs_org_created_idx
  on public.audit_logs (organization_id, created_at desc);

create index audit_logs_resource_idx
  on public.audit_logs (resource_type, resource_id);

-- Vector index (create after embeddings are populated):
-- create index document_chunks_embedding_hnsw_idx
--   on public.document_chunks
--   using hnsw (embedding extensions.vector_cosine_ops);
