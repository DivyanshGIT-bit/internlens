# InternLens

Automated Internship & Job Application Tracker with a Resume Matcher built for B.Tech. students.

## Architecture

```text
Frontend (React + TypeScript + Vite + Tailwind)
        │  REST (/api/v1 & /health)
        ▼
Backend (FastAPI + SQLAlchemy 2.0 Async + Alembic)
        ├── PostgreSQL 16 (Docker Compose) / SQLite (async local & pytest)
        ├── PDF/Text Extractor (pdfplumber → pypdf fallback, .pdf/.txt/.md)
        ├── Resume Matcher (TF-IDF cosine + B.Tech. skill taxonomy; optional LLM adapter)
        └── Reminder & Digest Service (in_app / console / webhook / email stub)
        ▲
        │  HTTP POST (optional X-Worker-Key)
Worker (APScheduler — interval polling + cron deadline digests)
```

### Stack
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, Pydantic v2, `pdfplumber`, `pypdf`, `scikit-learn` (plus optional `.[llm]` LangChain extra)
- **Database:** PostgreSQL 16 (`asyncpg`, native `JSONB`/`UUID`) with SQLite fallback (`aiosqlite`)
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, `lucide-react`
- **Worker:** APScheduler 3.x (`AsyncIOScheduler`), `httpx` with exponential backoff, `tzdata`
- **Tests & CI:** `pytest` + `pytest-asyncio` (async SQLite), `tsc --noEmit && vite build`, GitHub Actions

## Monorepo Layout

```text
internlens/
├── backend/                 # FastAPI API, ORM models, Alembic, matcher engine, pytest suite
├── frontend/                # React + TypeScript + Vite + Tailwind dark-mode console
├── worker/                  # APScheduler reminder polling & daily digest triggers
├── .github/workflows/ci.yml # CI: pytest, frontend typecheck/build, docker compose config
├── docker-compose.yml       # db (postgres:16), backend, worker, frontend
└── .env.example             # Environment variable template
```

## Core API Routes

| Area | Routes |
| --- | --- |
| Health | `GET /health` |
| Resumes | `POST /api/v1/resumes/upload`, `GET /api/v1/resumes`, `GET/PATCH/DELETE /api/v1/resumes/{resume_id}` |
| Applications | `POST /api/v1/applications`, `GET /api/v1/applications`, `GET /api/v1/applications/stats`, `GET/PATCH/DELETE /api/v1/applications/{application_id}` |
| Matching | `POST /api/v1/match/preview`, `POST /api/v1/applications/{application_id}/match` |
| Reminders & Digests | `POST/GET /api/v1/reminders`, `GET/PATCH/DELETE /api/v1/reminders/{reminder_id}`, `POST /api/v1/reminders/process-due`, `GET /api/v1/digests/preview`, `POST /api/v1/digests/run` |

Interactive OpenAPI docs: `http://localhost:8000/docs`.

## Quickstart — Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API & Swagger: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`
- PostgreSQL 16: `localhost:5432`

## Local Development (Without Docker)

### 1. Backend (`backend/`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

$env:DATABASE_URL="sqlite+aiosqlite:///./internlens.db"
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend (`frontend/`)
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

*(Vite proxies `/api` and `/health` to `http://localhost:8000` by default. Use `npm.cmd` / `npx.cmd` on Windows PowerShell if script execution policy blocks `npm.ps1`.)*

### 3. Worker (`worker/`)
```powershell
cd worker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

$env:BACKEND_INTERNAL_URL="http://127.0.0.1:8000"
# One-shot dry run:
python -m app.scheduler --run-once --dry-run
# Continuous scheduler:
python -m app.scheduler
```

## Verification & Tests

```powershell
# Backend async pytest suite (runs on in-memory SQLite, zero external DB required)
cd backend
.\.venv\Scripts\pytest.exe -v

# Frontend typecheck & production build
cd ..\frontend
npx.cmd tsc --noEmit
npm.cmd run build

# Docker Compose validation
cd ..
docker compose config -q
```

## Optional LLM Matcher

The default offline matcher (`MATCHER_PROVIDER=tfidf`) requires no API key. To enable the optional LangChain/LLM adapter:

```bash
pip install -e ".[llm]"
```

Set `MATCHER_PROVIDER=llm` and `LLM_API_KEY=<your-key>` (and optionally `LLM_MODEL`) in `.env`.
