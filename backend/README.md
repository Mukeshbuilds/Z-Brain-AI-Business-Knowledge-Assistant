# Z-Brain Backend (FastAPI)

FastAPI backend for **Z-Brain — AI-Powered Business Knowledge Assistant**, connected to Supabase PostgreSQL (`pgvector`), Supabase Auth, private Supabase Storage (`company-documents`), and Google Gemini (`gemini-embedding-001` + `gemini-3.5-flash-lite`).

## Local Development

1. Ensure `Z-Brain/.env` has:
   - `DATABASE_POOLER_URL` (or `DATABASE_URL`)
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `GEMINI_API_KEY`
   - `EMBEDDING_MODEL=gemini-embedding-001`
   - `EMBEDDING_DIMENSIONS=768`

2. Install dependencies:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

3. Run the API server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

4. Process any pending documents in `public.documents`:
   ```bash
   python scripts/ingest_pending.py
   ```

5. Run security tests and 28-question RAG evaluation:
   ```bash
   pytest tests/test_security_and_api.py -v
   python tests/run_rag_eval.py
   ```

## Render Deployment

- Connect the repository to Render using `backend/render.yaml` (or set Root Directory to `backend`).
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Set `DATABASE_POOLER_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, and `CORS_ORIGINS` (your Vercel URL) in Render environment variables.
