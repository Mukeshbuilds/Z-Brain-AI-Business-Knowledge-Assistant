# Z-Brain database architecture

This document is the hand-off for **Google Antigravity** and FastAPI. It describes the live Supabase project **Z-Brain Database** (region `ap-south-1`, ref `cxmlwzggqgipkwnghhft`).

## Principles

- Multi-tenant: every protected row carries `organization_id`.
- Original files stay in the private Storage bucket `company-documents`. PostgreSQL stores metadata and chunk text only.
- Embeddings use **Gemini `gemini-embedding-001`** with **`output_dimensionality: 768`**. Column type: `extensions.vector(768)`. Do not change dimension without rewriting the column.
- Do not insert random embeddings. Chunks may exist with `embedding IS NULL` and `documents.processing_status = 'pending'`.
- Never put `SUPABASE_SERVICE_ROLE_KEY` in a frontend. FastAPI uses it only on the server.
- Do not insert rows into `auth.users`. Profiles are created after real Auth signup.

## Embedding contract

| Item | Value |
|---|---|
| Model | `gemini-embedding-001` |
| Dimensions stored | 768 |
| Distance | cosine (`<=>`) |
| SQL function | `public.match_document_chunks(...)` |
| Index | HNSW commented in `database/indexes.sql` until vectors exist |

Backend must embed queries with the **same model and dimensionality**.

## Tables

```
organizations 1──* departments
     │ 1              │
     │                │
     └──* profiles *──┘
     │         │
     │         └── uploaded_by on documents
     └──* documents 1──* document_chunks
              │ 1
              └──* document_permissions
     └──* conversations 1──* messages
     └──* audit_logs
```

`profiles.id` = `auth.users.id`.

### Access model (`documents.access_scope`)

- `organization` — any member of the organisation.
- `department` — same `department_id` as the reader (admins always).
- `restricted` — row in `document_permissions` for the user or their department (admins always).

### Duplicate files

Unique `(organization_id, file_hash)` where `file_hash` is SHA-256 hex.

### Cascades

- Organisation delete cascades to departments, documents, chunks, permissions, conversations, messages, audit logs.
- Document delete cascades to chunks and permissions.
- Department delete on `documents.department_id` is **RESTRICT**.
- User delete sets `uploaded_by` / `audit_logs.user_id` null; conversations of that user cascade.

## Helper schema `app`

SECURITY DEFINER functions, always filtered by `auth.uid()`, not exposed as a Data API schema:

- `app.current_organization_id()`
- `app.current_department_id()`
- `app.current_role()`
- `app.is_org_admin()`
- `app.can_read_document(uuid)`

RLS on `document_chunks` uses `can_read_document`. `match_document_chunks` is **SECURITY INVOKER**, so those policies apply when called as the user.

If FastAPI uses the **service role**, RLS is bypassed. You **must** pass `filter_organization_id` (and enforce the same permission logic in SQL or in application code). Prefer calling `match_document_chunks` with the **user JWT** (authenticated role) so RLS stays in force.

## FastAPI connection

1. Copy `.env.example` to `.env` (never commit `.env`).
2. Use `DATABASE_URL` or `DATABASE_POOLER_URL` for SQLAlchemy/asyncpg. Direct `db.<ref>.supabase.co` may be IPv6-only; the pooler host is IPv4.
3. Use `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY` only for Storage uploads, Auth admin, and audit inserts.
4. Frontend uses the **publishable** key plus user JWT.

Suggested processing flow:

1. Admin uploads file to `company-documents` at `{organization_id}/{department_code}/{file_name}`.
2. Insert `documents` row: `processing_status = pending`, `file_hash` SHA-256, `storage_path` matching the object name.
3. Worker extracts text (PDF pages, DOCX paragraphs, XLSX sheet names).
4. Chunk with overlap; store `page_number` and `section_name`.
5. Embed each chunk with Gemini 768-d; update `embedding`; set document `ready`.
6. Query path: embed question → `match_document_chunks` → generate answer with citations → refuse if no chunk is relevant.

## Storage path convention

```
{organization_id}/{department_code}/{file_name}
```

Example organisation id: `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d`.

## Seeded demonstration tenant

- Organisation: **Z-Tech Solutions Pvt. Ltd.** (`z-tech-solutions`)
- Departments: HR, IT, FINANCE, TRAINING
- No Auth users / profiles (intentional)

## SQL sources

Apply in order: `schema.sql` → `indexes.sql` → `policies.sql` → `seed.sql`.
Document metadata inserts belong in a later data step (`scripts/register_documents.py`).
