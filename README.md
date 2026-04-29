# Meeting Assistant Flow

Production-grade AI Meeting Assistant backend built with FastAPI, CrewAI-style multi-agent orchestration, PostgreSQL, SQLAlchemy, Redis, and OpenRouter.

## Overview

This platform helps startups and enterprises automate the full meeting lifecycle:
- scheduling and participant coordination
- smart agenda generation
- transcript summarization and decision capture
- action item extraction and ownership tracking
- follow-up automation via email/Slack
- productivity and overload insights

## CrewAI Agent Architecture

`User Request -> Scheduler Agent -> Agenda Agent -> Research Agent -> Summary Agent -> Action Item Agent -> Follow-up Agent -> Insights Agent`

Modules are available under `app/agents/`, orchestrated by `app/crew/meeting_crew.py`.

## Stack

- Python 3.11+
- FastAPI + Pydantic v2
- SQLAlchemy ORM + Alembic
- PostgreSQL
- Redis + Celery
- OpenRouter API
- Docker + Docker Compose
- Pytest

## Project Structure

```text
app/
  api/routes/
  core/
  db/
  models/
  schemas/
  agents/
  tasks/
  crew/
  services/
  integrations/
  utils/
  tests/
main.py
```

## Setup

1. Create env file
   - `cp .env.example .env`
2. Install dependencies
   - `pip install -r requirements.txt`
3. Run infra and API
   - `docker compose up --build`
4. Run migrations
   - `alembic upgrade head`

## Environment Variables

- `DATABASE_URL`
- `JWT_SECRET`
- `REDIS_URL`
- `OPENROUTER_API_KEY`
- `OPENROUTER_BASE_URL`
- `OPENROUTER_MODEL`
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `SLACK_BOT_TOKEN`
- `PORT`

## Integrations

- Google Calendar (`app/integrations/google_calendar.py`)
- Gmail (`app/integrations/gmail.py`)
- Slack (`app/integrations/slack.py`)
- Meet/Zoom links generated in scheduling flow

## API Docs

- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Core APIs

- Auth: `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- Meetings: scheduling, agenda, summary, follow-up, actions
- Dashboard: `GET /dashboard/summary`, `GET /dashboard/insights`
- Admin: `GET /admin/users`, `GET /admin/stats`, `GET /admin/integrations`

## Sample Workflow

1. Manager logs in and schedules a meeting.
2. Scheduler agent normalizes request and participants.
3. Agenda agent generates focused agenda items.
4. Transcript gets summarized into decisions/blockers.
5. Action agent extracts assignments and due direction.
6. Follow-up agent drafts communication.
7. Insights agent computes efficiency and risk.

## Assumptions

- OAuth token exchange for Google/Slack is intentionally stubbed for secure deployment customization.
- OpenRouter calls fall back to deterministic responses when API key is unavailable.
- Team tenancy boundaries and encrypted secret storage should be extended before external production release.
