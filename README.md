# LawSync.io · AI Legal Automation System

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-0A2647?style=flat&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)

**Repository:** [github.com/YuvrajGupta1808/Lawsync.io](https://github.com/YuvrajGupta1808/Lawsync.io)

---

## Use case

**Who this is for:** Teams that must stay current on **local court rules, agendas, fee schedules, and policy changes** across multiple California counties—without spending hours clicking through different portals, PDFs, and inconsistent layouts.

**The problem:** Bay Area county legal sites are fragmented. Research is slow, documents arrive in mixed formats, and repetitive **Google Form–style filings** add manual work and compliance risk.

**What LawSync does:** LawSync.io is an **agentic legal automation system**. It runs end-to-end workflows that **discover, retrieve, and extract** county legal materials, then **normalize** them for analysis and comparison—plus **automate form-based steps** where those workflows are exposed on the web.

In practice, LawSync delivers:

1. **County-wide research in one workflow** — An agentic **Gemini Computer Use** stack (with **Playwright**) autonomously navigates and analyzes **five San Francisco Bay Area county** court websites, pulling **agendas, rule changes, and policy documents** through a single automated pipeline so teams spend less time on manual browsing and more time on decisions.
2. **Comparable, readable records** — Extracted materials are **normalized and consolidated** into a **structured, consistent format** so you can **compare across counties** without reconciling dozens of ad hoc PDFs and HTML pages by hand.
3. **Less manual form work** — A dedicated **form-filling agent** supports **Google Form–style** and similar web forms, cutting repetitive data entry and reducing errors tied to compliance workflows.

Under the hood, a **FastAPI** backend coordinates agents, APIs, and storage; a **React + Vite** dashboard supports operators. The sections below cover supported counties, setup, and technical capabilities.

---

## Technical capabilities

- Navigate complex county portals using **Gemini** with computer-use style automation (**Playwright**).
- **REST API** for scraping workflows, documents, and forms (`/api/v1`).
- **Async SQLAlchemy** persistence (default: local SQLite via `aiosqlite`).
- **Pydantic** models for validation and clean boundaries between agents, processors, and the API.

## Supported counties

| County        | Code           |
| ------------- | -------------- |
| San Francisco | `san_francisco` |
| Alameda       | `alameda`      |
| Contra Costa  | `contra_costa` |
| San Mateo     | `san_mateo`    |
| Santa Clara   | `santa_clara`  |

Configure the active set with `TARGET_COUNTIES` in `.env` (see below).

---

## Tech stack

| Layer    | Technologies |
| -------- | ------------ |
| Backend  | Python 3.11+, FastAPI, Uvicorn, SQLAlchemy 2 (async), Google Gen AI SDK, Playwright |
| Frontend | TypeScript, React 18, Vite 5, Tailwind CSS, shadcn/ui-style components |
| Data     | SQLite by default (override with `DATABASE_URL`) |

---

## Prerequisites

- **Python** 3.11 or newer  
- **Node.js** 18+ (for the frontend)  
- **Git**

---

## Quick start (backend)

```bash
git clone https://github.com/YuvrajGupta1808/Lawsync.io.git
cd Lawsync.io

python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

make install
cp .env.example .env
# Edit .env: set GEMINI_API_KEY and any optional variables (see table below).

make dev
```

- **API base:** `http://localhost:8000`  
- **OpenAPI / Swagger:** [http://localhost:8000/docs](http://localhost:8000/docs)  
- **Health check:** `GET http://localhost:8000/health`

---

## Quick start (frontend)

From the repository root:

```bash
cd frontend
npm ci
npm run dev
```

The dev server defaults to **port 5173** ([http://localhost:5173](http://localhost:5173)).

The UI talks to backend URLs via `VITE_*` variables (see **Frontend environment**). If unset, services fall back to local defaults (for example Scout-related calls often use `http://localhost:8000`).

---

## Environment variables

Create `.env` from `.env.example` and adjust as needed.

| Variable | Purpose |
| -------- | ------- |
| `GEMINI_API_KEY` | Google Gemini API key (required for agents) |
| `GOOGLE_CREDENTIALS_JSON` | Optional Google API credentials JSON string |
| `DATABASE_URL` | SQLAlchemy URL (default: SQLite file `lawsync.db`) |
| `TARGET_COUNTIES` | JSON array of county keys, e.g. `["san_francisco","alameda"]` |
| `LOG_LEVEL` | Logging verbosity (e.g. `INFO`) |

### Frontend (optional)

Set in `frontend/.env` or `frontend/.env.local` as needed:

| Variable | Purpose |
| -------- | ------- |
| `VITE_SCOUT_API_URL` | Scout agent API (default `http://localhost:8000`) |
| `VITE_BROWSER_AGENT_API_URL` | Browser agent (default `http://localhost:8001`) |
| `VITE_BROWSING_API_URL` | Browsing API (default `http://localhost:8003`) |
| `VITE_DEEP_API_URL` | Deep research API (default `http://localhost:8004`) |

---

## Makefile commands

| Command | Description |
| ------- | ----------- |
| `make install` | Editable install with dev extras, Chromium for Playwright |
| `make dev` | FastAPI with hot reload on port **8000** |
| `make test` | Run `pytest` |
| `make scrape` | Run the scraper agent module |

---

## Project layout

```
.
├── frontend/                 # Vite + React dashboard
├── src/lawsync/
│   ├── main.py               # FastAPI app, CORS, lifespan
│   ├── config.py             # Settings (pydantic-settings)
│   ├── agents/               # Gemini / Playwright agents
│   ├── api/routes/           # REST routers (scraping, documents, forms)
│   ├── processors/           # PDF / text normalization
│   ├── models/               # Domain, DB, and API schemas
│   └── db/                   # Engine, sessions, repositories
├── tests/                    # Pytest suite
├── Makefile
├── pyproject.toml
└── README.md
```

---

## API overview

Routers are mounted under **`/api/v1`** (see OpenAPI at `/docs` for request and response models). Top-level utilities:

- **`GET /health`** — Service liveness for load balancers and monitoring.

---

## Development notes

- Run **`make install`** once so Playwright browsers are available for scraping flows.
- Use **`make test`** before submitting changes that touch agents or persistence.
- Keep secrets out of version control; `.env` is gitignored.

For frontend-only work, use `npm run lint` and `npm test` inside `frontend/`.
