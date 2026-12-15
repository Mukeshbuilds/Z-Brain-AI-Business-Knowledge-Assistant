-- Z-Brain core schema
-- Target: existing Supabase project (do not recreate the database or vector extension)
-- Embedding contract: Gemini gemini-embedding-001 with output_dimensionality = 768
-- Do not insert placeholder embeddings.

create extension if not exists "uuid-ossp" with schema extensions;
create extension if not exists pgcrypto with schema extensions;
create extension if not exists vector with schema extensions;

create schema if not exists app;
revoke all on schema app from public;
grant usage on schema app to authenticated, service_role;

-- ---------------------------------------------------------------------------
-- Tables
-- ---------------------------------------------------------------------------

create table public.organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text not null,
  description text,
  owner_user_id uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  constraint organizations_name_not_blank check (char_length(btrim(name)) > 0),
  constraint organizations_slug_format check (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
  constraint organizations_slug_unique unique (slug)
);

comment on table public.organizations is 'Tenant companies. Each organisation is isolated from all others.';
comment on column public.organizations.owner_user_id is 'Nullable until the first real Auth admin is linked. Do not insert fake auth.users rows.';

create table public.departments (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations (id) on delete cascade,
  name text not null,
  code text not null,
  description text,
  created_at timestamptz not null default now(),
  constraint departments_name_not_blank check (char_length(btrim(name)) > 0),
  constraint departments_code_format check (code ~ '^[A-Z0-9_]+$'),
  constraint departments_org_code_unique unique (organization_id, code),
  constraint departments_org_name_unique unique (organization_id, name)
);

comment on table public.departments is 'Departments belong to exactly one organisation.';

create table public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  organization_id uuid not null references public.organizations (id) on delete cascade,
  department_id uuid references public.departments (id) on delete set null,
  full_name text not null,
  role text not null,
  created_at timestamptz not null default now(),
  constraint profiles_role_check check (role in ('admin', 'employee')),
  constraint profiles_full_name_not_blank check (char_length(btrim(full_name)) > 0)
);

comment on table public.profiles is 'Application profile for a Supabase Auth user. id must equal auth.users.id.';
comment on column public.profiles.role is 'admin = organisation administrator; employee = standard member.';

create table public.documents (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations (id) on delete cascade,
  department_id uuid references public.departments (id) on delete restrict,
  title text not null,
  description text,
  file_name text not null,
  file_type text not null,
  storage_bucket text not null default 'company-documents',
  storage_path text not null,
  file_size bigint,
  file_hash text,
  uploaded_by uuid references public.profiles (id) on delete set null,
  access_scope text not null default 'department',
  processing_status text not null default 'pending',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint documents_title_not_blank check (char_length(btrim(title)) > 0),
  constraint documents_file_type_check check (file_type in ('pdf', 'docx', 'xlsx', 'txt', 'md')),
  constraint documents_access_scope_check check (access_scope in ('organization', 'department', 'restricted')),
  constraint documents_processing_status_check check (processing_status in ('pending', 'processing', 'ready', 'failed')),
  constraint documents_file_size_non_negative check (file_size is null or file_size >= 0),
  constraint documents_file_hash_sha256 check (file_hash is null or file_hash ~ '^[a-f0-9]{64}$'),
  constraint documents_storage_bucket_check check (storage_bucket = 'company-documents'),
  constraint documents_org_storage_path_unique unique (organization_id, storage_path),
  constraint documents_org_file_hash_unique unique (organization_id, file_hash)
);

comment on table public.documents is 'Metadata only. Original files live in the private company-documents bucket.';
comment on column public.documents.access_scope is 'organization = all org members; department = same department; restricted = document_permissions rows.';
comment on column public.documents.file_hash is 'SHA-256 hex digest used to prevent duplicate uploads within one organisation.';

create table public.document_chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.documents (id) on delete cascade,
  organization_id uuid not null references public.organizations (id) on delete cascade,
  department_id uuid references public.departments (id) on delete set null,
  chunk_index integer not null,
  content text not null,
  page_number integer,
  section_name text,
  embedding extensions.vector(768),
  created_at timestamptz not null default now(),
  constraint document_chunks_index_non_negative check (chunk_index >= 0),
  constraint document_chunks_page_positive check (page_number is null or page_number > 0),
  constraint document_chunks_content_not_blank check (char_length(btrim(content)) > 0),
  constraint document_chunks_document_index_unique unique (document_id, chunk_index)
);

comment on table public.document_chunks is 'Chunked text for RAG. embedding is NULL until the Gemini pipeline runs.';
comment on column public.document_chunks.embedding is 'gemini-embedding-001, 768 dimensions, cosine distance. Do not insert random vectors.';
comment on column public.document_chunks.page_number is '1-based page for citations.';
comment on column public.document_chunks.section_name is 'Heading or sheet name used in source citations.';

create table public.document_permissions (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.documents (id) on delete cascade,
  organization_id uuid not null references public.organizations (id) on delete cascade,
  department_id uuid references public.departments (id) on delete cascade,
  user_id uuid references public.profiles (id) on delete cascade,
  access_level text not null default 'view',
  created_at timestamptz not null default now(),
  constraint document_permissions_access_level_check check (access_level in ('view', 'download', 'manage')),
  constraint document_permissions_subject_check check (user_id is not null or department_id is not null)
);

comment on table public.document_permissions is 'Explicit grants for restricted documents. Either user_id or department_id (or both) must be set.';

create table public.conversations (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations (id) on delete cascade,
  user_id uuid not null references public.profiles (id) on delete cascade,
  title text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations (id) on delete cascade,
  role text not null,
  content text not null,
  source_references jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now(),
  constraint messages_role_check check (role in ('user', 'assistant', 'system')),
  constraint messages_content_not_blank check (char_length(btrim(content)) > 0),
  constraint messages_source_references_array check (jsonb_typeof(source_references) = 'array')
);

comment on column public.messages.source_references is 'Citation array: [{document_id, title, page_number, section_name, chunk_id}].';

create table public.audit_logs (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid references public.organizations (id) on delete cascade,
  user_id uuid references public.profiles (id) on delete set null,
  action text not null,
  resource_type text not null,
  resource_id uuid,
  details jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  constraint audit_logs_action_not_blank check (char_length(btrim(action)) > 0),
  constraint audit_logs_details_object check (jsonb_typeof(details) = 'object')
);

comment on table public.audit_logs is 'Append-oriented audit trail. Authenticated clients may read (admins) but not insert; FastAPI uses the service role.';

-- ---------------------------------------------------------------------------
-- updated_at trigger
-- ---------------------------------------------------------------------------

create or replace function public.set_updated_at()
returns trigger
language plpgsql
security invoker
set search_path = public
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger documents_set_updated_at
  before update on public.documents
  for each row
  execute function public.set_updated_at();

create trigger conversations_set_updated_at
  before update on public.conversations
  for each row
  execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- RLS helper functions (private schema). SECURITY DEFINER only to read the
-- caller profile without RLS recursion. Always filtered by auth.uid().
-- ---------------------------------------------------------------------------

create or replace function app.current_organization_id()
returns uuid
language sql
stable
security definer
set search_path = ''
as $$
  select p.organization_id
  from public.profiles as p
  where p.id = (select auth.uid())
$$;

create or replace function app.current_department_id()
returns uuid
language sql
stable
security definer
set search_path = ''
as $$
  select p.department_id
  from public.profiles as p
  where p.id = (select auth.uid())
$$;

create or replace function app.current_role()
returns text
language sql
stable
security definer
set search_path = ''
as $$
  select p.role
  from public.profiles as p
  where p.id = (select auth.uid())
$$;

create or replace function app.is_org_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.profiles as p
    where p.id = (select auth.uid())
      and p.role = 'admin'
  )
$$;

create or replace function app.can_read_document(p_document_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.documents as d
    join public.profiles as p
      on p.id = (select auth.uid())
     and p.organization_id = d.organization_id
    where d.id = p_document_id
      and (
        p.role = 'admin'
        or d.access_scope = 'organization'
        or (
          d.access_scope = 'department'
          and d.department_id is not distinct from p.department_id
        )
        or (
          d.access_scope = 'restricted'
          and exists (
            select 1
            from public.document_permissions as perm
            where perm.document_id = d.id
              and perm.organization_id = p.organization_id
              and (
                perm.user_id = p.id
                or (perm.user_id is null and perm.department_id is not distinct from p.department_id)
              )
          )
        )
      )
  )
$$;

revoke all on function app.current_organization_id() from public;
revoke all on function app.current_department_id() from public;
revoke all on function app.current_role() from public;
revoke all on function app.is_org_admin() from public;
revoke all on function app.can_read_document(uuid) from public;

grant execute on function app.current_organization_id() to authenticated, service_role;
grant execute on function app.current_department_id() to authenticated, service_role;
grant execute on function app.current_role() to authenticated, service_role;
grant execute on function app.is_org_admin() to authenticated, service_role;
grant execute on function app.can_read_document(uuid) to authenticated, service_role;

-- ---------------------------------------------------------------------------
-- Vector search: SECURITY INVOKER so document_chunks RLS still applies.
-- FastAPI must still pass filter_organization_id. Do not use service role
-- for end-user retrieval unless the same filters are applied in SQL.
-- ---------------------------------------------------------------------------

create or replace function public.match_document_chunks(
  query_embedding extensions.vector(768),
  match_count integer default 8,
  match_threshold double precision default 0.25,
  filter_organization_id uuid default null,
  filter_department_id uuid default null
)
returns table (
  id uuid,
  document_id uuid,
  organization_id uuid,
  department_id uuid,
  chunk_index integer,
  content text,
  page_number integer,
  section_name text,
  similarity double precision
)
language sql
stable
security invoker
set search_path = public, extensions
as $$
  select
    c.id,
    c.document_id,
    c.organization_id,
    c.department_id,
    c.chunk_index,
    c.content,
    c.page_number,
    c.section_name,
    (1 - (c.embedding <=> query_embedding))::double precision as similarity
  from public.document_chunks as c
  where c.embedding is not null
    and (filter_organization_id is null or c.organization_id = filter_organization_id)
    and (filter_department_id is null or c.department_id = filter_department_id)
    and (c.embedding <=> query_embedding) < (1 - match_threshold)
  order by c.embedding <=> query_embedding
  limit least(coalesce(match_count, 8), 50)
$$;

comment on function public.match_document_chunks is 'Cosine similarity search over 768-d Gemini embeddings. RLS on document_chunks enforces access.';

revoke all on function public.match_document_chunks(extensions.vector, integer, double precision, uuid, uuid) from public;
grant execute on function public.match_document_chunks(extensions.vector, integer, double precision, uuid, uuid) to authenticated, service_role;

-- Table privileges: row access is enforced by RLS, not by hiding the table.
grant usage on schema public to authenticated;
grant select, insert, update, delete on
  public.organizations,
  public.departments,
  public.profiles,
  public.documents,
  public.document_chunks,
  public.document_permissions,
  public.conversations,
  public.messages
  to authenticated;
grant select on public.audit_logs to authenticated;
grant insert on public.audit_logs to service_role;
