-- Incremental migration 001: Add department_admin role support
-- Reason: Backend authorization requires three roles:
--   1. admin (organisation administrator)
--   2. department_admin (department administrator)
--   3. employee (standard member)

alter table public.profiles
  drop constraint if exists profiles_role_check;

alter table public.profiles
  add constraint profiles_role_check
  check (role in ('admin', 'department_admin', 'employee'));

comment on column public.profiles.role is
  'admin = organisation administrator; department_admin = department administrator; employee = standard member.';

create or replace function app.is_dept_admin()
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
      and p.role = 'department_admin'
      and p.department_id is not null
  )
$$;

revoke all on function app.is_dept_admin() from public;
grant execute on function app.is_dept_admin() to authenticated, service_role;

-- Allow department_admin to read, upload, update, and delete documents in their own department
drop policy if exists documents_insert_admin on public.documents;
create policy documents_insert_admin
  on public.documents
  for insert
  to authenticated
  with check (
    organization_id = (select app.current_organization_id())
    and (
      (select app.is_org_admin())
      or (
        (select app.is_dept_admin())
        and department_id is not distinct from (select app.current_department_id())
      )
    )
  );

drop policy if exists documents_update_admin on public.documents;
create policy documents_update_admin
  on public.documents
  for update
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (
      (select app.is_org_admin())
      or (
        (select app.is_dept_admin())
        and department_id is not distinct from (select app.current_department_id())
      )
    )
  )
  with check (
    organization_id = (select app.current_organization_id())
    and (
      (select app.is_org_admin())
      or (
        (select app.is_dept_admin())
        and department_id is not distinct from (select app.current_department_id())
      )
    )
  );

drop policy if exists documents_delete_admin on public.documents;
create policy documents_delete_admin
  on public.documents
  for delete
  to authenticated
  using (
    organization_id = (select app.current_organization_id())
    and (
      (select app.is_org_admin())
      or (
        (select app.is_dept_admin())
        and department_id is not distinct from (select app.current_department_id())
      )
    )
  );
