# Datasheet Specification Assistant — Deployment Guide

This guide details how to deploy the **Datasheet Spec Assistant** system locally using Docker Compose or to cloud platforms (Supabase, Vercel, Render, Railway).

---

## 1. Quick Local / Self-Hosted Deployment (Docker Compose)

The repository includes a complete `docker-compose.yml` that boots PostgreSQL with `pgvector`, the FastAPI backend, and the Next.js frontend in isolated containers.

### Steps:
```bash
# 1. Clone the repository
git clone https://github.com/salmandaher/Datasheet-Specifications-Assistant.git
cd Datasheet-Specifications-Assistant

# 2. Set environment variables (e.g. OpenAI or Gemini key)
export OPENAI_API_KEY="your-openai-api-key"

# 3. Spin up full stack
docker compose up --build -d
```

- **Frontend Interface**: `http://localhost:3000`
- **FastAPI Backend**: `http://localhost:8000`
- **Interactive Swagger API Docs**: `http://localhost:8000/docs`

---

## 2. Cloud Database Deployment (Supabase / Neon with `pgvector`)

### Step 1: Create PostgreSQL Database with `pgvector`
1. Create a project on [Supabase](https://supabase.com) or [Neon.tech](https://neon.tech).
2. Execute the schema initialization script in the SQL editor:
   - Run the contents of `backend/app/db/schema.sql`.

### Step 2: Set Database URL
In your backend environment settings, provide your connection string:
```env
DATABASE_URL="postgresql://postgres:[PASSWORD]@[HOST]:5432/postgres?sslmode=require"
```

---

## 3. Backend Deployment (Render / Railway / Fly.io)

1. Connect your GitHub repository `salmandaher/Datasheet-Specifications-Assistant`.
2. Set build settings:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000`
3. Configure Environment Variables:
   - `DATABASE_URL`: Your PostgreSQL connection string.
   - `LLM_PROVIDER`: `openai` or `gemini`.
   - `OPENAI_API_KEY`: Your API key.

---

## 4. Frontend Deployment (Vercel)

1. Import the repository into [Vercel](https://vercel.com).
2. Set Framework Preset: `Next.js`.
3. Set **Root Directory**: `frontend`.
4. Add Environment Variable:
   - `NEXT_PUBLIC_API_URL`: `https://your-backend-render-app.onrender.com`
5. Click **Deploy**.

---

## Environment Variables Reference

| Variable | Description | Default | Required for Cloud |
| --- | --- | --- | --- |
| `DATABASE_URL` | PostgreSQL connection URL with pgvector | Local SQLite fallback | Yes |
| `LLM_PROVIDER` | Provider selection (`openai`, `gemini`, `mock`) | `mock` | Yes |
| `OPENAI_API_KEY` | OpenAI API Credential Key | `""` | If LLM_PROVIDER=openai |
| `GEMINI_API_KEY` | Google Gemini API Key | `""` | If LLM_PROVIDER=gemini |
| `NEXT_PUBLIC_API_URL` | Frontend pointer to backend URL | `http://127.0.0.1:8000` | Yes |
