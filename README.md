# ExpenseAI - Smart Expense Tracker

AI-powered expense tracker that extracts transactions from bank PDF statements, categorizes them using AI, and provides financial insights.

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?style=flat&logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-336791?style=flat&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind-38B2AC?style=flat&logo=tailwind-css&logoColor=white)

## Features

- **PDF Upload & Parsing** - Upload bank statement PDFs (including password-protected ones) and automatically extract transactions
- **AI Categorization** - Transactions are categorized using OpenAI LLM with rule-based fallback
- **Interactive Dashboard** - Pie charts, bar charts, spending breakdowns, and monthly trends via Recharts
- **Editable Transactions** - Edit categories, amounts, and descriptions inline
- **AI Insights** - Top spending categories, saving suggestions, recurring expense detection
- **AI Chat** - Query your spending patterns in natural language
- **CSV Export** - Download all transactions as CSV
- **JWT Authentication** - Secure user registration and login
- **Modern UI** - Clean fintech-style design with Tailwind CSS

## Tech Stack

### Backend
- **FastAPI** - High-performance Python web framework
- **SQLAlchemy** - ORM with PostgreSQL
- **Alembic** - Database migrations
- **Gunicorn + Uvicorn** - Production ASGI server
- **pdfplumber + pikepdf** - PDF parsing and decryption
- **OpenAI** - LLM-powered categorization and insights
- **JWT** - Authentication via python-jose

### Frontend
- **React 18** - UI framework
- **Tailwind CSS** - Utility-first styling
- **Recharts** - Charts and data visualization
- **React Router** - Client-side routing
- **Axios** - HTTP client
- **Lucide React** - Icon library

## Quick Start

### Using Docker Compose

```bash
# Clone the repository
git clone https://github.com/lazy106/kjhjgj.git
cd kjhjgj

# Copy environment variables
cp .env.example .env

# Start all services
docker compose up --build
```

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### Manual Setup

#### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/expense_tracker
export SECRET_KEY=your-secret-key

# Run with uvicorn (development)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run with gunicorn (production)
gunicorn -c gunicorn.conf.py app.main:app
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://postgres:postgres@db:5432/expense_tracker` |
| `SECRET_KEY` | JWT signing secret | (change in production) |
| `OPENAI_API_KEY` | OpenAI API key (optional) | (empty - uses rule-based fallback) |
| `CORS_ORIGINS` | Allowed CORS origins | `http://localhost:5173,http://localhost:3000` |
| `VITE_API_URL` | Backend API URL for frontend | `http://localhost:8000` |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Login (returns JWT) |
| GET | `/api/auth/me` | Get current user |
| POST | `/api/upload` | Upload PDF statement |
| GET | `/api/transactions` | List transactions |
| PUT | `/api/update/{id}` | Update transaction |
| DELETE | `/api/transactions/{id}` | Delete transaction |
| GET | `/api/transactions/export/csv` | Export CSV |
| GET | `/api/insights` | Get AI insights |
| POST | `/api/chat` | Chat about spending |

## Supabase PostgreSQL

To connect to Supabase, update your `DATABASE_URL`:

```
DATABASE_URL=postgresql://postgres:[PASSWORD]@db.[PROJECT_REF].supabase.co:5432/postgres
```

## Deployment

### Backend (Docker)
The backend is fully Dockerized and deploy-ready. Use the provided `Dockerfile` and `docker-compose.yml`.

### Frontend (Vercel)
```bash
cd frontend
npm run build
# Deploy the `dist` folder to Vercel
```

Set the `VITE_API_URL` environment variable in Vercel to point to your deployed backend.

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app entry
│   │   ├── config.py          # Settings & env vars
│   │   ├── database.py        # SQLAlchemy setup
│   │   ├── models.py          # DB models
│   │   ├── schemas.py         # Pydantic schemas
│   │   ├── auth.py            # JWT authentication
│   │   ├── routers/           # API routes
│   │   │   ├── auth.py
│   │   │   ├── upload.py
│   │   │   ├── transactions.py
│   │   │   └── insights.py
│   │   ├── services/          # Business logic
│   │   │   ├── pdf_parser.py
│   │   │   ├── categorizer.py
│   │   │   └── insights.py
│   │   └── utils/
│   │       └── logger.py
│   ├── alembic/               # DB migrations
│   ├── Dockerfile
│   ├── gunicorn.conf.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   │   └── Layout.jsx
│   │   ├── pages/
│   │   │   ├── Login.jsx
│   │   │   ├── Register.jsx
│   │   │   ├── Upload.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Transactions.jsx
│   │   │   └── Insights.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   └── context/
│   │       └── AuthContext.jsx
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── .env.example
```
