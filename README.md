# Expense Tracker

A production-ready SaaS-style expense tracker that extracts transactions from bank PDF statements, categorizes them with an LLM (with a rules-based fallback), and produces dashboards, insights, and a chat interface for exploring your spending.

## Stack

- **Backend**: FastAPI, SQLAlchemy, PostgreSQL, JWT auth, Gunicorn + Uvicorn workers, Docker
- **PDF parsing**: `pdfplumber` with `pikepdf` for password-protected PDFs
- **AI**: OpenAI-compatible LLM for categorization, insights, and chat (rules fallback)
- **Frontend**: React + Vite + TypeScript + Tailwind + Recharts
- **DB**: Postgres (Supabase-compatible)
- **Deploy**: Docker (backend), Vercel (frontend)

## Monorepo layout

```
backend/   FastAPI service + Dockerfile + alembic
frontend/  React + Vite app
```

## Quick start (local dev)

### 1. Database

Start a local Postgres (or use Supabase):

```bash
docker run -d --name expense-pg -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=expenses -p 5432:5432 postgres:16
```

### 2. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # edit DATABASE_URL, JWT_SECRET, OPENAI_API_KEY
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Backend runs at http://localhost:8000 — OpenAPI docs at http://localhost:8000/docs.

### 3. Frontend

```bash
cd frontend
npm install
cp .env.example .env   # set VITE_API_URL=http://localhost:8000
npm run dev
```

Frontend runs at http://localhost:5173.

### All-in-one with docker-compose

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

## API surface

| Method | Path                       | Description                         |
| ------ | -------------------------- | ----------------------------------- |
| POST   | `/api/v1/auth/register`    | Register a user                     |
| POST   | `/api/v1/auth/login`       | Obtain a JWT                        |
| GET    | `/api/v1/auth/me`          | Current user                        |
| POST   | `/api/v1/upload`           | Upload a PDF (+ optional password)  |
| GET    | `/api/v1/transactions`     | List transactions (filters/paging)  |
| PATCH  | `/api/v1/transactions/{id}`| Edit category / description         |
| GET    | `/api/v1/transactions/export.csv` | CSV export                   |
| GET    | `/api/v1/insights`         | AI-generated insights               |
| POST   | `/api/v1/chat`             | Ask questions about your spending   |

## Configuration

See `backend/.env.example` and `frontend/.env.example`. Key vars:

- `DATABASE_URL` — Postgres URL, e.g. Supabase `postgresql://user:pass@host:5432/postgres`
- `JWT_SECRET` — long random string
- `OPENAI_API_KEY` — optional; without it the app falls back to rules-based categorization and canned insight templates
- `OPENAI_MODEL` — defaults to `gpt-4o-mini`
- `CORS_ORIGINS` — comma-separated list of allowed origins (e.g. `http://localhost:5173,https://your-app.vercel.app`)

## Deployment

### Backend (Docker)

```bash
docker build -t expense-backend ./backend
docker run -p 8000:8000 --env-file backend/.env expense-backend
```

Works on Fly.io, Render, Railway, ECS, etc. Entry point runs Gunicorn with Uvicorn workers.

### Frontend (Vercel)

- Root directory: `frontend`
- Framework preset: Vite
- Build command: `npm run build`
- Output directory: `dist`
- Env var: `VITE_API_URL=https://<your-backend-host>`

### Database (Supabase)

- Create a Supabase project, grab the connection string from **Project Settings → Database**.
- Set `DATABASE_URL` in the backend env.
- Run `alembic upgrade head` once against it.

## License

MIT
