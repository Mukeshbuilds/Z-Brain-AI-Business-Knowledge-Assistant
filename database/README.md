# Database SQL

Apply **in this order** against the existing Supabase project (do not create a new project):

1. `schema.sql` — tables, checks, `app` helpers, `match_document_chunks`
2. `indexes.sql` — btree/GIN/partial unique indexes (HNSW commented until embeddings exist)
3. `policies.sql` — RLS + storage policies
4. `seed.sql` — fictional Z-Tech organisation and four departments

`apply_sql.py` runs that sequence using `.env`. It never prints credentials.

Embedding column: `extensions.vector(768)` for Gemini `gemini-embedding-001`. Leave embeddings null until the backend pipeline runs.
