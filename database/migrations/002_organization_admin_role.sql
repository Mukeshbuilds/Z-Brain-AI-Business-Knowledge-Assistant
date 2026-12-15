-- Incremental migration 002: Enforce exactly two roles (organization_admin, employee)
-- Reason: Refine Z-Brain to Organization Admin + Employee model (no department_admin).

update public.profiles
set role = 'organization_admin'
where role = 'admin';

update public.profiles
set role = 'employee'
where role = 'department_admin';

alter table public.profiles
  drop constraint if exists profiles_role_check;

alter table public.profiles
  add constraint profiles_role_check
  check (role in ('organization_admin', 'employee'));

comment on column public.profiles.role is
  'organization_admin = organisation administrator; employee = standard member.';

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
      and p.role = 'organization_admin'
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
        p.role = 'organization_admin'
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

drop policy if exists documents_insert_admin on public.documents;
create policy documents_insert_admin
  on public.documents
  for insert
  to authenticated
  with check (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

drop policy if exists documents_update_admin on public.documents;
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

drop policy if exists documents_delete_admin on public.documents;
create policy documents_delete_admin
  on public.documents
  for delete
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (select app.is_org_admin())
  );

drop function if exists app.is_dept_admin();
