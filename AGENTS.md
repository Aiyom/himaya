# Himaya (حماية) — PDPL Compliance Platform

## Project Overview
Saudi PDPL compliance SaaS platform. Helps companies in Saudi Arabia discover, protect, and manage personal data to comply with the Personal Data Protection Law.

## Key Principles
- **Data never leaves the client** — Himaya Agent runs on-premise, only metadata sent to cloud
- **100% local AI** — Jais LLM, CAMeL Tools, no external API calls (OpenAI, Google, etc.)
- **Arabic-first** — all UI is RTL, all generated documents in Arabic
- **Saudi-hosted** — all infrastructure within KSA

## Tech Stack
- **Backend:** Python 3.12+ / FastAPI / PostgreSQL / Redis
- **Frontend:** React 18+ / TypeScript / RTL support (Arabic)
- **AI:** Jais (13-30B) via vLLM, CAMeL Tools for NER, regex for PII patterns
- **Agent:** Python Docker container deployed on-premise at client
- **Infra:** Docker / Docker Compose / Saudi cloud hosting

## Project Structure
```
himaya/
├── backend/          # FastAPI backend
│   ├── app/
│   │   ├── api/      # REST endpoints
│   │   ├── core/     # Config, auth, database
│   │   ├── models/   # SQLAlchemy models
│   │   ├── services/ # Business logic
│   │   └── agents/   # LLM integration (Jais, CAMeL)
│   └── tests/
├── frontend/         # React SPA
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── utils/
│   │   └── i18n/     # Arabic/English translations
│   └── public/
├── agent/            # On-premise scanning agent
│   ├── src/
│   └── tests/
├── docs/             # Specs, design docs
├── scripts/          # Dev/deploy scripts
└── infra/            # Docker, docker-compose, deployment configs
```

## Commands
- Backend: `cd backend && uvicorn app.main:app --reload`
- Frontend: `cd frontend && npm run dev`
- Agent: `cd agent && python -m src.main`
- Tests: `cd backend && pytest` / `cd frontend && npm test`

## Coding Conventions
- Python: PEP 8, type hints, async where possible
- React: Functional components, hooks, TypeScript strict mode
- All user-facing strings must support Arabic (RTL)
- API responses follow standard format: `{data, error, meta}`
- Git: conventional commits (feat:, fix:, docs:, etc.)

## MVP Modules (8 weeks)
1. Data Discovery — PII scanning agent + dashboard
2. Policy Generator — Jais LLM + Arabic document templates
3. ROPA — Data processing registry with visual editor
