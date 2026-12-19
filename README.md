# InternLens

Automated Internship & Job Application Tracker with a Resume Matcher for B.Tech. students.

## Stack
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, Pydantic v2, `pdfplumber`/`pypdf`, `scikit-learn` (TF-IDF + optional LLM-ready matcher interface)
- **Database:** PostgreSQL 16 (with SQLite async fallback for local tests)
- **Frontend:** React, TypeScript, Vite, Tailwind CSS
- **Worker:** APScheduler (async) for deadline reminders & digest checks

## Status
- [x] **Phase 1:** Monorepo & infrastructure scaffold (`docker-compose.yml`, `.env.example`, `.gitignore`, backend/worker/frontend skeletons)
- [x] **Phase 2:** Database layer (`config.py`, `database.py`, `security.py`, `Resume`/`Application`/`Reminder` ORM models, Alembic `0001_initial_schema.py`)
- [ ] **Phase 3:** PDF extraction, skill taxonomy & Resume Matcher
- [ ] **Phase 4:** FastAPI app (`app/main.py`) & `/api/v1` endpoints
- [ ] **Phase 5:** Worker scheduler & reminder/digest jobs
- [ ] **Phase 6:** Frontend UI pages & components
- [ ] **Phase 7:** Tests & build verification

## Quick Check (Phase 2 — Database Migrations)
Copy `.env.example` to `.env`, then run migrations locally (SQLite fallback) or against PostgreSQL:

```bash
cd backend
python -m venv .venv
# Activate virtualenv, then:
pip install -e ".[dev]"

# Using SQLite fallback:
DATABASE_URL="sqlite+aiosqlite:///./internlens.db" alembic upgrade head
DATABASE_URL="sqlite+aiosqlite:///./internlens.db" alembic current
```

On Windows PowerShell:
```powershell
$env:DATABASE_URL="sqlite+aiosqlite:///./internlens.db"
alembic upgrade head
alembic current
```
