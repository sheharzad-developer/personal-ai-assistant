# Personal AI Executive Assistant

An AI assistant that plans multi-step requests, works with Gmail and Google Calendar, and **always asks for your approval before it acts**.

Ask it to "send an email to Sam about the Q3 budget" or "schedule a meeting with Ali". It shows its plan, drafts the email or event, and waits. Nothing is sent or created until you click **Approve**.

![The assistant shows its plan and a drafted email, waiting for approval](docs/screenshots/assistant.png)

| Dashboard (dark mode) | Approval center |
|---|---|
| ![Dashboard in dark mode with tasks, pending approvals and recent conversations](docs/screenshots/dashboard-dark.png) | ![Approval center with an email and a calendar event waiting for approval](docs/screenshots/approvals.png) |

## Features

- **Dashboard:** open, due and overdue tasks, actions waiting for you, recent conversations and quick actions.
- **AI assistant:** a chat that shows its plan and asks before it acts.
- **Approval center:** see exactly what will be sent or created, then approve or decline. Each action can be decided only once.
- **Tasks:** to-dos with priorities, due dates and filters.
- **Settings:** profile, timezone, password, theme (light, dark or match your device), memory and Google connection.
- **Secure:** hashed passwords, sign-out that takes effect immediately, rate limits, and no personal data in logs.
- **Accessible and responsive:** works with a keyboard and a screen reader, on phones, tablets and desktops.

## Status

The app is complete and tested: frontend, backend, database, sign-in, tasks and approvals. The AI agent (LLM, LangGraph, and the Gmail and Calendar tools) is being built separately and plugs into a single function ([how](docs/agent-integration.md)). Until then, a mock agent stands in. The whole app works, but no real emails are sent and no real events are created.

Built with React 19 and TypeScript (Vite), FastAPI, SQLAlchemy and PostgreSQL 17. Tested with pytest, Vitest and Playwright.

## Getting started

You need Git, Docker Desktop, Python 3 and Node.js.

**1. Clone the repository and start the database** (PostgreSQL, on port 5433):

```bash
git clone https://github.com/sheharzad-developer/personal-ai-assistant.git
cd personal-ai-assistant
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

Fill in `JWT_SECRET_KEY` and `TOKEN_ENCRYPTION_KEY` in `backend/.env`. The commands to generate them are in the file.

**3. Start the API** (from `backend/`):

```bash
source venv/bin/activate
alembic upgrade head
uvicorn app.main:app --reload --reload-dir app
```

**4. Start the frontend** (in a second terminal):

```bash
cd frontend
npm install      # first time only
npm run dev
```

Open http://localhost:5173 and create an account. The API docs are at http://127.0.0.1:8000/docs.

Try the mock agent with "Send an email to sam@example.com about the budget", "Schedule a meeting with ali@example.com" or "Remember that I prefer morning meetings". To connect a real Google account, see [Connecting Google](docs/configuration.md#connecting-google).

## Running the tests

```bash
# Backend, from backend/ with the venv active (uses a separate test database)
pytest

# Frontend, from frontend/
npm test                          # unit tests
npm run build && npm run lint     # type check, build and lint
npm run test:e2e                  # end-to-end in Chrome, on desktop and phone screens
```

The end-to-end tests start their own servers and use their own database, so your dev setup is untouched. They need Docker running and Google Chrome ([details](docs/configuration.md#end-to-end-tests)).

## Documentation

- [Architecture](docs/architecture.md): how the pieces fit, security and project structure
- [Agent contract](docs/api-contract.md): chat → approval → result, with examples
- [API reference](docs/api.md): every endpoint and error code
- [Agent integration](docs/agent-integration.md): plugging in the real agent
- [Database](docs/database.md): tables and migrations
- [Configuration](docs/configuration.md): environment variables and Google setup
