# Architecture

```
Browser (React + TypeScript, Vite)
   │  HTTPS / JSON, Authorization: Bearer <JWT>
   ▼
FastAPI backend ── routes (app/api/routes) → services (app/services) → models (app/models)
   │                                 │
   │                                 └── agent.run() / agent.resume()   (app/agent, in-process)
   ▼
PostgreSQL 17 (Docker, host port 5433)
```

## Who owns what

| Part | Owner | Where |
|---|---|---|
| Frontend: pages, approval UI, theme | Person 1 | `frontend/` |
| API, auth, database, tasks, approvals, memory storage, Google OAuth | Person 1 | `backend/app/` (everything except `agent/`) |
| The contract between the two | both | `backend/app/agent/interface.py`, [api-contract.md](api-contract.md) |
| LLM, LangGraph graph, tools, Gmail/Calendar calls | Person 2 | `backend/app/agent/` (own package), returned from `get_agent()` |

Until Person 2's agent is plugged in, `MockAgent` (`backend/app/agent/mock.py`) stands in. It follows the same contract, so the frontend and backend need no changes when the real agent arrives.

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
│   │   └── agent/          the AI agent: contract, mock, and the real agent's package
│   ├── migrations/         Alembic migrations
│   └── tests/              pytest
├── frontend/
│   ├── src/
│   │   ├── pages/          Dashboard, Chat, Tasks, Approvals, Settings, Login, Register
│   │   ├── components/     approval card, layout, plan steps…
│   │   ├── api/            API client and types
│   │   └── auth/           sign-in state and settings
│   └── e2e/                Playwright tests
└── docs/                   these docs and the README screenshots
```

## Backend layers

- **Routes** (`app/api/routes/`) handle HTTP only: parse the request, get the user from the token, call a service, shape the response.
- **Dependencies** (`app/api/deps.py`): `CurrentUser` checks the token. It looks at the signature, expiry, sign-out list and password-change version. `SessionDep` provides a database session. `AgentDep` provides the agent.
- **Services** (`app/services/`) hold the rules: send a message and store the reply, decide an approval exactly once, accounts and settings, Google OAuth.
- **Models** (`app/models/`) are SQLAlchemy tables; **schemas** (`app/schemas/`) are the Pydantic request and response shapes.
- **Core** (`app/core/`) holds config, security (JWT, Argon2, Fernet), errors, logging and rate limiting.

There's no separate repository layer. Services query with SQLAlchemy directly, which keeps a small app easy to follow.

## The approval flow

1. `POST /api/agent/chat`: the backend saves the user's message, marks the conversation `running` and commits. It then calls `agent.run()` without holding a database lock.
2. If the reply contains a `pending_approval`, the backend stores it as a `pending_actions` row with status `pending` and returns its `action_id`.
3. The frontend shows an approval card with exactly the stored `details`.
4. `POST /api/approvals/{id}/decision`: the backend locks the row (`SELECT … FOR UPDATE`) and checks it's still `pending`. It then calls `agent.resume()` with the stored details (never details from the browser) and records the result. A second decision gets `409`.

## Security

- **Passwords:** hashed with Argon2.
- **Sign-in:** a JWT signed with `JWT_SECRET_KEY`, carrying the user id, a token id (`jti`) and a session version.
  - **Sign-out** stores the token id in `revoked_tokens` until the token would have expired anyway.
  - **Password change:** changing the password bumps the session version. Every older token stops working, and the device that made the change gets a fresh token.
- **Identity:** the user always comes from the token. No request body or query has a `user_id`; one that is sent is ignored.
- **Ownership:** every query filters by the signed-in user. Another user's id returns `404`.
- **Google tokens:** encrypted at rest with Fernet (`TOKEN_ENCRYPTION_KEY`).
- **Rate limiting:** login and register are limited per IP address, chat per user. The limiter keeps its counts in memory in each server process. That's enough for one server; several servers would need a shared store such as Redis.
- **Logging:** one line per request with method, path (no query string), status, duration and request id. Bodies, headers, tokens and query strings are never logged, and HTTP client libraries are kept at WARNING so they don't log URLs.
- **CORS:** only `CORS_ORIGINS` (by default the Vite dev server), with the methods and headers the app uses.
- **Errors:** a crash returns a generic `internal_error`; the details go to the server log only.

## Frontend

- **Routing** (`src/App.tsx`): sign-in and register pages for guests. Signed-in users get the Dashboard (`/`), Assistant (`/chat`, `/chat/:id`), Tasks, Approvals and Settings pages, inside `Layout` (the sidebar, or a top bar on phones).
- **State:** `AuthProvider` holds the user, token and settings. The token is stored in `localStorage`, and pages fetch their own data through `src/api/client.ts`. When several requests overlap, the newest one wins, so a slow, stale response can't overwrite fresh data.
- **Theme:** Light, Dark, or Match my device. It's saved to the account and to `localStorage`. A small script in `index.html` applies it before the first paint, so the page never flashes the wrong theme. Colours are CSS variables in `src/index.css`.
- **Accessibility:**
  - Navigation: a skip link, a labelled main navigation, and visible focus rings.
  - Screen readers: errors are announced (`role="alert"`), the chat log and agent status are live regions, and approval cards are labelled sections.
  - Motion and layout: reduced-motion preferences are respected, and layouts fit phone, tablet and desktop widths.

## Tests

| Suite | Tool | What it covers |
|---|---|---|
| `backend/tests/` | pytest + FastAPI TestClient | every endpoint, the contract, ownership, sign-out, password change, rate limits, logs without secrets, agent crashes |
| `frontend/src/**/*.test.tsx` | Vitest + React Testing Library | approval card, chat, tasks, dashboard, routing |
| `frontend/e2e/` | Playwright (system Chrome) | sign-up/sign-in/sign-out, approve/decline, tasks, settings and dark mode, phone-sized screens, all against the real backend and a separate database |
