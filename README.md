# Personal AI Executive Assistant

An AI assistant that plans multi-step requests, works with Gmail and Google Calendar, and **always asks for your approval before it acts**.

Ask it to "send an email to Sam about the Q3 budget" or "schedule a meeting with Ali". It shows its plan, drafts the email or event, and waits. Nothing is sent or created until you click **Approve**.

## Features

- **Dashboard:** open tasks, what's due today or overdue, actions waiting for approval, recent conversations and quick actions.
- **AI assistant:** a chat with the plan shown under each reply, a live agent status and approval cards inside the conversation.
- **Approval center:** every action the assistant wants to take, with exactly what will be sent or created. Each one can be approved or declined once.
- **Tasks:** create, edit, filter and complete to-dos with priorities and due dates.
- **Settings:**
  - **Profile:** name, timezone and password.
  - **Appearance and defaults:** theme (light, dark or match your device) and the default task priority.
  - **Memory:** what the assistant remembers about you.
  - **Google:** connect your account.
- **Security:**
  - Passwords are hashed with Argon2, and sign-in uses JWT tokens.
  - Signing out kills the token immediately, and changing your password signs out your other devices.
  - Rate limits apply to login, sign-up and chat.
  - Logs contain no personal data.
  - Every request is checked against the signed-in user.
- **Accessible and responsive:** keyboard navigation, screen-reader announcements and layouts for phone, tablet and desktop.

## Project status

| Part | Owner | Status |
|---|---|---|
| Frontend (React) | Person 1 | Done |
| Backend API, database, auth (FastAPI + PostgreSQL) | Person 1 | Done |
| Tasks, approvals, settings, memory storage, Google sign-in flow | Person 1 | Done |
| Tests (pytest, Vitest, Playwright) and docs | Person 1 | Done |
| AI agent: LLM, LangGraph, tool calling, Gmail and Calendar actions | Person 2 | In progress. A **mock agent** stands in for now |

The mock agent follows the same contract as the real one, so the whole app works today. It just doesn't send real emails or create real events. When the real agent is ready, it plugs into one function, with no other changes needed ([docs/agent-integration.md](docs/agent-integration.md)).

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, React Router, plain CSS with CSS variables for theming |
| Backend | Python, FastAPI, SQLAlchemy 2, Alembic, Pydantic |
| Database | PostgreSQL 17 (Docker) |
| Auth and security | JWT (PyJWT), Argon2 (pwdlib), Fernet encryption for Google tokens |
| Tests | pytest, Vitest, React Testing Library, Playwright |

## Project structure

```
personal-ai-assistant/
├── docker-compose.yml      PostgreSQL on port 5433
├── backend/
│   ├── app/
│   │   ├── api/routes/     HTTP endpoints
│   │   ├── services/       business rules (chat, approvals, accounts…)
│   │   ├── models/         database tables
│   │   ├── schemas/        request and response shapes
│   │   ├── core/           config, security, logging, rate limiting
│   │   └── agent/          the AI agent: contract, mock, and Person 2's code
│   ├── migrations/         Alembic migrations
│   └── tests/              pytest
├── frontend/
│   ├── src/
│   │   ├── pages/          Dashboard, Chat, Tasks, Approvals, Settings, Login, Register
│   │   ├── components/     approval card, layout, plan steps…
│   │   ├── api/            API client and types
│   │   └── auth/           sign-in state and settings
│   └── e2e/                Playwright tests
└── docs/                   architecture, API, contract, database, configuration
```

## Getting started

You need **Docker Desktop**, **Python 3** and **Node.js**.

**1. Start the database.** PostgreSQL runs in Docker on port 5433, so it doesn't clash with a Postgres installed directly on your machine:

```bash
docker compose up -d
```

**2. Set up the backend** (first time only):

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Then fill in `JWT_SECRET_KEY` and `TOKEN_ENCRYPTION_KEY` in `backend/.env`. The commands to generate each one are in the file. Never commit `.env`.

**3. Apply migrations and start the API** (from `backend/`):

```bash
source venv/bin/activate   # needed in every new terminal
alembic upgrade head
uvicorn app.main:app --reload --reload-dir app
```

Check it at http://127.0.0.1:8000/health/db, which should say `"database": "connected"`. The interactive API docs are at http://127.0.0.1:8000/docs.

**4. Start the frontend** (in a second terminal):

```bash
cd frontend
npm install      # first time only
npm run dev
```

Open http://localhost:5173 and create an account.

### Try it with the mock agent

- "Send an email to sam@example.com about the budget": drafts an email and waits for your approval
- "Schedule a meeting with ali@example.com": proposes a calendar event for tomorrow at 10:00
- "Remember that I prefer morning meetings": saves a memory (see Settings)

Approve or decline from the chat, the Dashboard or the Approvals page.

## Running the tests

```bash
# Backend: uses a separate personal_assistant_test database (Docker must be running)
cd backend && source venv/bin/activate && pytest

# Frontend: unit tests, type check and build, lint
cd frontend && npm test && npm run build && npm run lint

# End-to-end, in a real browser against the real backend
cd frontend && npm run test:e2e
```

The end-to-end tests:

- start their own API on port 8010 and their own frontend on port 5180, so your dev servers can keep running;
- use a separate `personal_assistant_e2e` database that is rebuilt on every run;
- need Docker running, `backend/venv` set up and Google Chrome installed. Without Chrome, run `npx playwright install chromium` and set `PW_CHANNEL=chromium`;
- run on a desktop browser and on a phone-sized screen.

## Connecting Google (optional)

1. In Google Cloud Console, create an OAuth client of type "Web application".
2. Add the redirect URI `http://localhost:8000/api/google/callback`.
3. Enable the Gmail API and the Google Calendar API.
4. Put `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `backend/.env` and restart the API.
5. In the app, go to **Settings → Connect Google**.

Tokens are stored encrypted. The agent reads them with `get_google_tokens()`.

## API overview

All routes are under `/api`. Every route except register and login needs the header `Authorization: Bearer <token>`. Errors always have the shape `{"error": {"code": "...", "message": "..."}}`.

| Area | Routes |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` |
| Users | `GET/PATCH /users/me`, `POST /users/me/password`, `GET/PATCH /users/me/settings` |
| Conversations | `GET/POST /conversations`, `GET/DELETE /conversations/{id}` |
| Agent | `POST /agent/chat`, `GET /agent/status/{conversation_id}` |
| Approvals | `GET /approvals`, `GET /approvals/{action_id}`, `POST /approvals/{action_id}/decision` |
| Tasks | `GET/POST /tasks`, `GET/PATCH/DELETE /tasks/{id}` |
| Memory | `GET /memories`, `DELETE /memories`, `DELETE /memories/{id}` |
| Google | `GET /google/status`, `GET /google/connect`, `DELETE /google/connection` |

## Documentation

| Doc | What's in it |
|---|---|
| [Architecture](docs/architecture.md) | how the pieces fit together, security, who owns what |
| [Agent contract](docs/api-contract.md) | chat → pending approval → decision → result, with real examples |
| [API reference](docs/api.md) | every endpoint and error code |
| [Agent integration](docs/agent-integration.md) | for Person 2: plugging in the real agent |
| [Database](docs/database.md) | tables and migrations |
| [Configuration](docs/configuration.md) | all environment variables |
