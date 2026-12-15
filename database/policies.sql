-- Z-Brain Row Level Security
-- Principle: authenticated users never see another organisation's rows.
-- anon has no policies (and no grants beyond defaults).
-- Helper functions live in schema app and always filter by auth.uid().

-- Revoke Data API execution of the platform RLS auto-enable event-trigger helper.
revoke execute on function public.rls_auto_enable() from public, anon, authenticated;

alter table public.organizations enable row level security;
alter table public.departments enable row level security;
alter table public.profiles enable row level security;
alter table public.documents enable row level security;
alter table public.document_chunks enable row level security;
alter table public.document_permissions enable row level security;
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.audit_logs enable row level security;

alter table public.organizations force row level security;
alter table public.departments force row level security;
alter table public.profiles force row level security;
alter table public.documents force row level security;
alter table public.document_chunks force row level security;
alter table public.document_permissions force row level security;
alter table public.conversations force row level security;
alter table public.messages force row level security;
alter table public.audit_logs force row level security;

-- organizations
create policy organizations_select_own
  on public.organizations
  for select
  to authenticated
  using (id = (select app.current_organization_id()));

create policy organizations_update_admin
  on public.organizations
  for update
  to authenticated
  using (
    id = (select app.current_organization_id())
    and (select app.is_org_admin())
  )
  with check (
    id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

-- departments
create policy departments_select_own_org
  on public.departments
  for select
  to authenticated
  using (organization_id = (select app.current_organization_id()));

create policy departments_insert_admin
  on public.departments
  for insert
  to authenticated
  with check (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

create policy departments_update_admin
  on public.departments
  for update
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  )
  with check (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

create policy departments_delete_admin
  on public.departments
  for delete
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

-- profiles
create policy profiles_select_self_or_admin
  on public.profiles
  for select
  to authenticated
  using (
    id = (select auth.uid())
    or (
      organization_id = (select app.current_organization_id())
      and (select app.is_org_admin())
    )
  );

create policy profiles_update_self_or_admin
  on public.profiles
  for update
  to authenticated
  using (
    id = (select auth.uid())
    or (
      organization_id = (select app.current_organization_id())
      and (select app.is_org_admin())
    )
  )
  with check (
    organization_id = (select app.current_organization_id())
    and (
      id = (select auth.uid())
      or (select app.is_org_admin())
    )
  );

-- No insert/delete policies for profiles: created after real Auth signup via backend/service role.

-- documents
create policy documents_select_permitted
  on public.documents
  for select
  to authenticated
  using ((select app.can_read_document(id)));

create policy documents_insert_admin
  on public.documents
  for insert
  to authenticated
  with check (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

create policy documents_update_admin
  on public.documents
  for update
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  )
  with check (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

create policy documents_delete_admin
  on public.documents
  for delete
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

-- document_chunks: readable only when the parent document is readable.
-- Writes go through the embedding pipeline (service role) or org admins.
create policy document_chunks_select_permitted
  on public.document_chunks
  for select
  to authenticated
  using ((select app.can_read_document(document_id)));

create policy document_chunks_write_admin
  on public.document_chunks
  for insert
  to authenticated
  with check (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
    and (select app.can_read_document(document_id))
  );

create policy document_chunks_update_admin
  on public.document_chunks
  for update
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  )
  with check (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

create policy document_chunks_delete_admin
  on public.document_chunks
  for delete
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

-- document_permissions
create policy document_permissions_select_admin_or_self
  on public.document_permissions
  for select
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (
      (select app.is_org_admin())
      or user_id = (select auth.uid())
      or department_id = (select app.current_department_id())
    )
  );

create policy document_permissions_insert_admin
  on public.document_permissions
  for insert
  to authenticated
  with check (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

create policy document_permissions_update_admin
  on public.document_permissions
  for update
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  )
  with check (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

create policy document_permissions_delete_admin
  on public.document_permissions
  for delete
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

-- conversations
create policy conversations_select_own
  on public.conversations
  for select
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (
      user_id = (select auth.uid())
      or (select app.is_org_admin())
    )
  );

create policy conversations_insert_own
  on public.conversations
  for insert
  to authenticated
  with check (
    organization_id = (select app.current_organization_id())
    and user_id = (select auth.uid())
  );

create policy conversations_update_own
  on public.conversations
  for update
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and user_id = (select auth.uid())
  )
  with check (
    organization_id = (select app.current_organization_id())
    and user_id = (select auth.uid())
  );

create policy conversations_delete_own
  on public.conversations
  for delete
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (
      user_id = (select auth.uid())
      or (select app.is_org_admin())
    )
  );

-- messages
create policy messages_select_own_conversation
  on public.messages
  for select
  to authenticated
  using (
    exists (
      select 1
      from public.conversations as c
      where c.id = messages.conversation_id
        and c.organization_id = (select app.current_organization_id())
        and (
          c.user_id = (select auth.uid())
          or (select app.is_org_admin())
        )
    )
  );

create policy messages_insert_own_conversation
  on public.messages
  for insert
  to authenticated
  with check (
    exists (
      select 1
      from public.conversations as c
      where c.id = messages.conversation_id
        and c.organization_id = (select app.current_organization_id())
        and c.user_id = (select auth.uid())
    )
  );

-- audit_logs: admins read their org; no client inserts
create policy audit_logs_select_admin
  on public.audit_logs
  for select
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

-- Storage: private company-documents bucket.
-- Path convention: {organization_id}/{department_code}/{file_name}
create policy storage_company_documents_select
  on storage.objects
  for select
  to authenticated
  using (
    bucket_id = 'company-documents'
    and (storage.foldername(name))[1] = (select app.current_organization_id()::text)
    and (
      (select app.is_org_admin())
      or exists (
        select 1
        from public.documents as d
        where d.storage_bucket = 'company-documents'
          and d.storage_path = name
          and (select app.can_read_document(d.id))
      )
    )
  );

create policy storage_company_documents_insert_admin
  on storage.objects
  for insert
  to authenticated
  with check (
    bucket_id = 'company-documents'
    and (storage.foldername(name))[1] = (select app.current_organization_id()::text)
    and (select app.is_org_admin())
  );

create policy storage_company_documents_update_admin
  on storage.objects
  for update
  to authenticated
  using (
    bucket_id = 'company-documents'
    and (storage.foldername(name))[1] = (select app.current_organization_id()::text)
    and (select app.is_org_admin())
  )
  with check (
    bucket_id = 'company-documents'
    and (storage.foldername(name))[1] = (select app.current_organization_id()::text)
    and (select app.is_org_admin())
  );

create policy storage_company_documents_delete_admin
  on storage.objects
  for delete
  to authenticated
  using (
    bucket_id = 'company-documents'
    and (storage.foldername(name))[1] = (select app.current_organization_id()::text)
    and (select app.is_org_admin())
  );
