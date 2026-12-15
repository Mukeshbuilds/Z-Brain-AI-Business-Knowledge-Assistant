-- Incremental migration 003: Add job_title (employee post) and avatar_path to profiles
-- Reason: Support displaying employee post/designation and private profile photo upload.

alter table public.profiles
  add column if not exists job_title text,
  add column if not exists avatar_path text;

comment on column public.profiles.job_title is 'Employee post / designation (e.g. Software Engineer).';
comment on column public.profiles.avatar_path is 'Storage path in company-documents bucket for profile photo.';
