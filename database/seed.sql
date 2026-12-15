-- Z-Brain fictional demonstration seed
-- All organisation, department, and later document rows are FICTIONAL.
-- They are not real legal policies of any company.
-- Do not insert auth.users or profiles here.

insert into public.organizations (id, name, slug, description, owner_user_id)
values (
  '3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d',
  'Z-Tech Solutions Pvt. Ltd.',
  'z-tech-solutions',
  'FICTIONAL DEMONSTRATION COMPANY for the Z-Brain RAG prototype. Not a real employer. All policies, figures, and procedures are invented for software testing.',
  null
)
on conflict (id) do nothing;

insert into public.departments (id, organization_id, name, code, description)
values
  (
    '3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c51',
    '3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d',
    'Human Resources',
    'HR',
    'FICTIONAL HR department for leave, handbook, WFH, and onboarding documents.'
  ),
  (
    '3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c52',
    '3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d',
    'Information Technology',
    'IT',
    'FICTIONAL IT department for security guidelines and project development standards.'
  ),
  (
    '3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c53',
    '3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d',
    'Finance',
    'FINANCE',
    'FICTIONAL Finance department for salary-structure demonstration data.'
  ),
  (
    '3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c54',
    '3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d',
    'Training and Development',
    'TRAINING',
    'FICTIONAL Training department for L&D policy and related materials.'
  )
on conflict (id) do nothing;
