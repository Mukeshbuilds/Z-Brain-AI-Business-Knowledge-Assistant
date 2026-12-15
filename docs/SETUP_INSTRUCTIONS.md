# Setup instructions (Antigravity / local)

## 1. Project layout

Work in the `Z-Brain` folder. It is intended to be reused as-is by Google Antigravity.

## 2. Environment

1. Copy `.env.example` to `.env`.
2. Fill `DATABASE_URL` or `DATABASE_POOLER_URL` from Supabase → Project Settings → Database.
3. Fill `SUPABASE_URL` (`https://cxmlwzggqgipkwnghhft.supabase.co`).
4. Fill `SUPABASE_SERVICE_ROLE_KEY` from Project Settings → API. **Server only.**
5. URL-encode spaces in the database password (`%20`).
6. If `db.<ref>.supabase.co` is IPv6-only on your network, use the **pooler** host (IPv4) on port `6543` with username `postgres.<project_ref>`.

Do not commit `.env`.

## 3. Apply database SQL

Preferred: reconnect **Supabase MCP** in Cursor and apply `database/schema.sql`, `indexes.sql`, `policies.sql`, `seed.sql` as migrations (non-destructive).

Fallback:

```text
pip install python-dotenv psycopg2-binary
python database/apply_sql.py
```

Confirm:

```sql
select name, slug from public.organizations;
select code, name from public.departments order by code;
select tablename, rowsecurity from pg_tables where schemaname = 'public';
```

Do not recreate the `vector` extension or the `company-documents` bucket.

## 4. Sample documents

Already generated under `sample_documents/`. To rebuild:

```text
pip install reportlab python-docx openpyxl
cd sample_documents
python generate_documents.py
```

## 5. Upload and metadata

```text
pip install supabase python-dotenv
python scripts/register_and_upload.py
```

Requires a working DB connection **and** `SUPABASE_SERVICE_ROLE_KEY`. The script:

- uploads originals to the private `company-documents` bucket
- inserts `documents` rows with SHA-256 hashes
- does **not** create embeddings or Auth users

## 6. FastAPI later (Antigravity)

- Connect with the user JWT for reads so RLS applies.
- Use service role only for uploads, chunk writes, and audit inserts.
- Embed with `gemini-embedding-001` at 768 dimensions.
- Call `match_document_chunks` with `filter_organization_id`.
- If no chunk is similar enough, return insufficient information (see `test_dataset/`).

## 7. Auth users

Create real users in Supabase Auth, then insert matching `profiles` rows (`id` = `auth.users.id`). Do not insert into `auth.users` from SQL.
