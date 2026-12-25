# Personal AI Executive Assistant

An agentic AI assistant that plans multi-step requests, works with Gmail and Google Calendar, and asks for approval before it acts.

- **frontend/**: React + TypeScript (Vite). Dashboard, AI assistant chat, tasks, approval center, settings, light and dark mode. Works on phones, tablets and desktops.
- **backend/**: FastAPI + PostgreSQL. Auth (with sign-out and password change), tasks, conversations, approvals, memory, Google connection, rate limiting and request logging.
- **backend/app/agent/**: the AI agent. A mock agent ships for now; the real LangGraph agent plugs in here ([docs/agent-integration.md](docs/agent-integration.md)).

## Docs

| Doc | For |
|---|---|
| [docs/architecture.md](docs/architecture.md) | how the pieces fit, security, who owns what |
| [docs/api-contract.md](docs/api-contract.md) | the agent contract: chat → pending approval → decision → result, with examples |
| [docs/api.md](docs/api.md) | every endpoint and error code |
| [docs/agent-integration.md](docs/agent-integration.md) | Person 2: plugging in the real agent |
| [docs/database.md](docs/database.md) | tables and migrations |
| [docs/configuration.md](docs/configuration.md) | environment variables |

## Run it locally

You need Docker Desktop, Python 3 and Node.js.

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

Then fill in `JWT_SECRET_KEY` and `TOKEN_ENCRYPTION_KEY` in `.env`. The commands to generate each one are in the file.

**3. Apply migrations and start the API** (from `backend/`):

```bash
source venv/bin/activate   # needed in every new terminal
alembic upgrade head
uvicorn app.main:app --reload --reload-dir app
```

Check it at http://127.0.0.1:8000/health/db (it should say `"database": "connected"`). The interactive API docs are at http://127.0.0.1:8000/docs.

**4. Start the frontend** (in a second terminal):

```bash
cd frontend
npm install      # first time only
npm run dev
```

Open http://localhost:5173 and create an account. Vite forwards `/api` requests to the backend on port 8000. To use a backend somewhere else, set `API_PROXY_TARGET`, for example `API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev`.

### Try the mock agent

Until the real agent is plugged in, the chat runs on a mock that does nothing for real:

- "Send an email to sam@example.com about the budget": proposes an email and waits for your approval
- "Schedule a meeting with ali@example.com": proposes a calendar event for tomorrow at 10:00
- "Remember that I prefer morning meetings": saves a memory (see Settings)

## Tests and checks

```bash
# Backend: pytest, against a separate personal_assistant_test database (Docker must be running)
cd backend && source venv/bin/activate && pytest

# Frontend: unit tests (Vitest + React Testing Library), type check + build, lint
cd frontend && npm test && npm run build && npm run lint

# End-to-end (Playwright): starts its own API on :8010 and Vite on :5180,
# against a personal_assistant_e2e database it rebuilds every run
cd frontend && npm run test:e2e
```

The e2e tests need Docker running, `backend/venv` set up, and Google Chrome installed. Without Chrome, run `npx playwright install chromium` and set `PW_CHANNEL=chromium`. They run on a desktop browser and on a phone-sized screen.

## Connecting Google (optional)

1. In Google Cloud Console, create an OAuth client of type "Web application".
2. Add the redirect URI `http://localhost:8000/api/google/callback`.
3. Enable the Gmail API and the Google Calendar API.
4. Put `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `backend/.env` and restart the API.
5. Use **Settings → Connect Google**.

Tokens are stored encrypted. The agent reads them with `get_google_tokens()` (see [docs/agent-integration.md](docs/agent-integration.md)).

## API overview

All routes are under `/api` and, except register and login, need the header `Authorization: Bearer <token>`. Errors always have the shape `{"error": {"code": "...", "message": "...", "details": [...]}}`.

| Area | Routes |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` |
| Users | `GET/PATCH /users/me`, `POST /users/me/password`, `GET/PATCH /users/me/settings` |
| Conversations | `GET/POST /conversations`, `GET/DELETE /conversations/{id}` |
| Agent | `POST /agent/chat`, `GET /agent/status/{conversation_id}` |
| Approvals | `GET /approvals?status=pending\|decided`, `GET /approvals/{action_id}`, `POST /approvals/{action_id}/decision` with `{"action_id": "...", "decision": "approved"\|"declined"}` |
| Tasks | `GET/POST /tasks`, `GET/PATCH/DELETE /tasks/{id}` |
| Memory | `GET /memories`, `DELETE /memories`, `DELETE /memories/{id}` |
| Google | `GET /google/status`, `GET /google/connect`, `DELETE /google/connection` |

Details and error codes: [docs/api.md](docs/api.md). The agent flow with examples: [docs/api-contract.md](docs/api-contract.md).

## Database migrations

Tables are managed with Alembic. After adding or changing a model in `backend/app/models/` (and importing it in `backend/app/models/__init__.py`), run from `backend/`:

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

Check the generated file first: see [docs/database.md](docs/database.md#migrations).
# personal-ai-assistant
