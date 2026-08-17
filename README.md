# LeadGenAI

**AI-Powered B2B Lead Generation & Intelligent Outreach Automation**

LeadGenAI is a working, agentic AI application that takes a target customer
profile and produces a scored, qualified, and explainable list of B2B
leads — each with AI-drafted (human-reviewed) outreach — using a modular
pipeline of Claude-powered agents plus a transparent, rule-based scoring
system.

> ⚠️ **This is a research/prospecting tool, not a spam tool.** It never
> auto-sends outreach. Every message requires human approval, and demo
> data is always clearly labeled as demo data.

---

## Features

- **Campaign builder** — define an industry, location, keywords, ideal
  customer profile, target decision-maker role, and company size range.
- **Multi-agent AI pipeline** — Lead Research Agent → Qualification Agent
  → Personalization Agent, each a separate, independently testable
  service, each backed by a Pydantic schema that validates Claude's JSON
  output.
- **Transparent scoring** — the 0–100 lead score is always computed by a
  deterministic, documented rule-based formula (industry/location/size/
  business-need/tech-signals/decision-maker fit). Claude explains the
  score and lists matching/negative factors — it never invents the
  number.
- **Anti-hallucination guardrails** — the personalization agent is
  explicitly instructed never to invent company facts, names, revenue,
  or technologies, and falls back to a clearly-labeled generic template
  when it lacks real signal.
- **Human-in-the-loop outreach** — every AI-drafted message sits behind
  an "AI-generated outreach — Review required" gate with Approve / Edit /
  Reject actions. Sending is disabled unless a real email provider is
  explicitly wired up (not included).
- **Demo mode** — works fully with zero external APIs configured. Ships
  with a default demo campaign, *"AI Automation for Restaurants,"* and 15
  realistic sample companies, all clearly flagged as demo data.
- **Dashboard** — lead funnel metrics, score distribution, leads by
  industry/campaign, and a searchable/filterable lead table with CSV
  export (All / Qualified / Hot).
- **Graceful degradation** — a failing website, a missing API key, or a
  malformed AI response never crashes the pipeline; the affected company
  is skipped/logged and the run continues.

---

## Architecture

```
User → Campaign form (Streamlit)
     → POST /api/campaigns/{id}/generate (FastAPI)
     → pipeline.py orchestrates, per company:
         1. lead_sources.py      -> discover companies (DemoLeadSource today)
         2. scraper.py           -> fetch public website text (robots.txt-aware)
         3. lead_researcher.py   -> Agent 1: structured company research
         4. lead_scorer.py       -> rule-based score + Agent 2: qualification/reasoning
         5. personalization.py   -> Agent 3: draft outreach (grounded in research only)
     → saved to SQLite via SQLAlchemy models
     → Streamlit dashboard reads back through the same REST API
```

Every AI service degrades to a clearly-labeled rule-based/template
fallback when `ANTHROPIC_API_KEY` is not configured or a Claude call
fails, so the whole pipeline is fully testable offline.

### Tech stack

| Layer      | Tech |
|------------|------|
| Backend    | FastAPI, SQLAlchemy, Pydantic, Uvicorn |
| AI         | Anthropic Claude API (`claude-sonnet-4-6`) |
| Frontend   | Streamlit, Plotly, Pandas |
| Scraping   | httpx, BeautifulSoup (robots.txt-respecting) |
| Database   | SQLite (dev) — models use portable types, so pointing `DATABASE_URL` at Postgres works without code changes |
| Auth       | bcrypt-hashed passwords (basic architecture, as scoped) |
| Testing    | pytest |
| Deployment | Docker, docker-compose |

### Project structure

```
LeadGenAI/
├── backend/
│   ├── main.py            FastAPI app, startup, error handling
│   ├── database.py        Engine/session/init_db
│   ├── models.py          SQLAlchemy models (User, Campaign, Lead, Research)
│   ├── schemas.py         Pydantic request/response + AI-output schemas
│   ├── crud.py             DB access functions
│   ├── config.py          Settings from environment
│   ├── auth.py            Password hashing
│   ├── api/
│   │   ├── campaigns.py   POST/GET campaigns, POST .../generate
│   │   ├── leads.py       list/filter/detail/update/delete/export/approve
│   │   └── analytics.py   GET /api/analytics
│   ├── services/
│   │   ├── claude_service.py   Anthropic API wrapper (single point of failure handling)
│   │   ├── lead_sources.py     LeadSource interface + DemoLeadSource
│   │   ├── scraper.py          robots.txt-aware website fetcher
│   │   ├── lead_researcher.py  Agent 1
│   │   ├── lead_scorer.py      rule-based scoring + Agent 2
│   │   ├── personalization.py  Agent 3
│   │   └── pipeline.py         orchestrates the full run
│   └── utils/helpers.py    JSON parsing, URL helpers, logging setup
├── frontend/
│   ├── app.py              Streamlit dashboard (all pages)
│   └── api_client.py        HTTP client wrapper
├── tests/
│   ├── conftest.py          isolated per-test SQLite DB + TestClient
│   ├── test_leads.py        model/CRUD tests
│   ├── test_scoring.py      scoring-framework tests
│   └── test_api.py          endpoint tests, demo mode, validation
├── seed_demo.py             seeds the default "AI Automation for Restaurants" campaign
├── run.py                   `python run.py` starts the backend
├── .env.example
├── requirements.txt
├── Dockerfile / docker-compose.yml
└── pytest.ini
```

---

## Installation

```bash
git clone <this-repo>
cd LeadGenAI
python -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt
cp .env.example .env
```

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Enables real Claude AI analysis. Without it, every agent uses a clearly-labeled rule-based/template fallback. | unset |
| `DATABASE_URL` | SQLAlchemy connection string. | `sqlite:///./data/leadgenai.db` |
| `DEMO_MODE` | Uses the bundled demo lead source when true. | `true` |
| `SECRET_KEY` | Reserved for auth token signing if extended. | dev placeholder — change in production |
| `EMAIL_PROVIDER_ENABLED` | Outreach sending stays off unless this is wired to a real provider (not implemented here by design). | `false` |

Never commit `.env` — only `.env.example` is tracked.

## Running locally

Terminal 1 — backend:
```bash
python run.py
# or: uvicorn backend.main:app --reload
```

Terminal 2 — frontend:
```bash
streamlit run frontend/app.py
```

Optional — seed the default demo campaign ahead of time:
```bash
python seed_demo.py
```

Open the dashboard at `http://localhost:8501`. The API docs are at
`http://localhost:8000/docs` (FastAPI's built-in Swagger UI).

## Demo mode

With `DEMO_MODE=true` (the default) and no lead-provider API configured,
campaign generation pulls from a bundled, clearly-labeled demo dataset
(`backend/services/lead_sources.py`) instead of a live discovery
provider. The dashboard shows a **"Demo Mode"** banner, and every demo
lead is flagged `is_demo=True` in the database — demo companies are never
presented as real discovered leads.

## Claude API setup

1. Create a key at https://console.anthropic.com/
2. Put it in `.env` as `ANTHROPIC_API_KEY=sk-ant-...`
3. Restart the backend.

Without a key, `claude_service.is_configured` is `False` and every agent
uses its rule-based/template fallback path — the app still runs and the
pipeline still produces scored, classified leads.

## Database setup

SQLite is created automatically on first run (`backend/database.py:init_db`)
at `data/leadgenai.db`. To use Postgres instead, just set:
```
DATABASE_URL=postgresql://user:password@host:5432/leadgenai
```
No model changes are required — all columns use portable SQLAlchemy types.

## API documentation

Interactive docs: `http://localhost:8000/docs`

Key endpoints:
```
POST   /api/campaigns
GET    /api/campaigns
GET    /api/campaigns/{id}
POST   /api/campaigns/{id}/generate?limit=15
GET    /api/leads?status=&industry=&location=&campaign_id=&min_score=
GET    /api/leads/{id}
PUT    /api/leads/{id}
DELETE /api/leads/{id}
GET    /api/leads/export?scope=all|qualified|hot
POST   /api/leads/{id}/approve-outreach?decision=Approved|Rejected
GET    /api/analytics
```

## Testing

```bash
pytest
```

Tests cover models/CRUD, the scoring framework (thresholds, per-category
caps, determinism with/without Claude configured), API endpoints
(including 404s and validation errors), demo-mode generation, and CSV
export. Each test runs against an isolated per-test SQLite database.

> Note: in the environment this project was generated in, outbound
> network access was unavailable, so dependencies could not be `pip
> install`-ed and `pytest` could not be executed here. Every file was
> syntax-checked with `python -m py_compile`. Run `pip install -r
> requirements.txt && pytest` locally to execute the suite.

## Docker

```bash
docker compose up --build
```
This starts the FastAPI backend on `:8000` and the Streamlit dashboard on
`:8501`, sharing the same image and a `./data` volume for the SQLite file.

## Ethical / legal considerations

- Only publicly available information is used; the scraper checks
  `robots.txt` before fetching and never attempts to bypass logins,
  CAPTCHAs, paywalls, or anti-bot protections.
- The AI is explicitly instructed never to invent company facts,
  employee names, revenue, or technologies — unknown information is
  reported as unknown, not guessed.
- No outreach is ever sent automatically. A human must explicitly
  approve each message, and actual sending requires wiring up a real,
  separately-configured email provider (not included).
- Demo data is always labeled as demo data and is never presented as a
  real discovered lead.
- You are responsible for complying with applicable laws (e.g. CAN-SPAM,
  GDPR, CCPA) and each target website's terms of service before using
  this tool against real data or sending real outreach.

## Future improvements

- Real `LeadSource` implementations (business directories, CRM/company-data
  APIs) behind the existing `LeadSource` interface.
- A real outreach-sending integration (e.g. SendGrid/SES) gated behind
  `EMAIL_PROVIDER_ENABLED` and per-message approval.
- JWT-based session auth for the dashboard (password hashing is already
  in place in `backend/auth.py`).
- Background job queue (e.g. Celery/RQ) so lead generation runs
  asynchronously instead of blocking the request.
- Deduplication of leads across campaigns by domain.

## Portfolio description

*LeadGenAI is an agentic AI automation platform that chains three
Claude-powered agents (research → qualification → personalization) with
a transparent, deterministic scoring engine to turn a target-customer
description into a reviewable, explainable list of B2B leads — built
with FastAPI, SQLAlchemy, and Streamlit, fully testable offline via a
clearly-labeled demo mode, and designed around anti-hallucination and
human-approval guardrails rather than mass automated outreach.*
