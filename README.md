# Certificate Manager

A full-stack certification request and approval workflow platform that replaces email/spreadsheet-based processes with a structured, auditable, AI-assisted pipeline.

## What it does

Covers the complete certification lifecycle:

**Request → Manager Approval → Completion → Certificate Upload → AI Verification → Reimbursement → Analytics**

- **Employee** — submit certification requests, track portfolio, upload certificate, claim reimbursement, view role-based suggestions
- **Manager** — approve/reject with financial context, AI-assisted certificate verification, reimbursement decisions, team budget view
- **Admin / HR** — org-wide spend, approval rates, skill coverage, realized vs wasted spend

## Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI + SQLAlchemy + SQLite |
| Frontend | React 18 + Vite |
| AI | OpenAI GPT-4o (multimodal certificate extraction) |
| Testing | pytest + Vitest + Playwright |

## Quick start

```bash
# Backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# API docs at http://localhost:8000/docs

# Frontend
cd frontend && npm install && npm run dev
# App at http://localhost:5173
```

## Environment setup

```bash
# backend/.env
OPENAI_API_KEY=sk-...
DATABASE_URL=sqlite:///./app.db

# frontend/.env
VITE_API_BASE_URL=http://localhost:8000
```

## Demo users

| Name | Role | Email |
|---|---|---|
| Admin User | Admin | admin@demo.com |
| Rohan Verma | Manager | rohan@demo.com |
| Neha Kulkarni | Manager | neha@demo.com |
| Priya Sharma | Employee (Backend Dev) | priya@demo.com |
| Arjun Mehta | Employee (DevOps) | arjun@demo.com |
| Sara Iqbal | Employee (AI/ML) | sara@demo.com |
| Kunal Bose | Employee (Frontend Dev) | kunal@demo.com |
| Divya Nair | Employee (Data Eng) | divya@demo.com |

Login with email only — no password needed for demo.

## Database reset

```bash
rm backend/app.db    # deletes all data
# restart uvicorn — tables recreated and reseeded automatically
```

## Project structure

```
.claude/          # skills, agents, specs, plans, design docs
backend/          # FastAPI app
frontend/         # React + Vite app
tests/e2e/        # Playwright end-to-end tests
CLAUDE.md         # Claude Code guidance for this repo
```
