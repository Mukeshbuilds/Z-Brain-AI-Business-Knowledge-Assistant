# Z-Brain Frontend (React + Vite + TypeScript + Tailwind CSS)

Enterprise SaaS frontend for **Z-Brain — AI-Powered Business Knowledge Assistant**.

## Local Development

1. Install dependencies:
   ```bash
   cd frontend
   npm install
   ```

2. Start the Vite dev server (proxies `/api` and `/health` to `http://localhost:8000`):
   ```bash
   npm run dev
   ```

3. Build for production:
   ```bash
   npm run build
   ```

## Vercel Deployment

- Set Root Directory to `frontend`.
- Framework Preset: `Vite`.
- Environment Variable:
  - `VITE_API_BASE_URL`: Your deployed Render backend URL (e.g. `https://z-brain-api.onrender.com`).
- Never place `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_POOLER_URL`, or `GEMINI_API_KEY` in frontend environment variables.
