# Configuration

## Backend (`backend/.env`)

Copy `backend/.env.example` to `backend/.env`. The `.env` file is git-ignored; never commit it. A real environment variable overrides the same name in `.env`.

| Variable | Required | Default | What it does |
|---|---|---|---|
| `DATABASE_URL` | yes | none | e.g. `postgresql+psycopg://assistant_user:assistant_password@localhost:5433/personal_assistant` |
| `JWT_SECRET_KEY` | yes | none | signs sign-in tokens. Generate with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Changing it signs everyone out |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | `1440` | how long a sign-in lasts |
| `TOKEN_ENCRYPTION_KEY` | for Google | none | Fernet key that encrypts stored Google tokens. Generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Changing it makes stored Google tokens unreadable, so users must reconnect |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | for Google | none | from the Google Cloud OAuth client |
| `GOOGLE_REDIRECT_URI` | no | `http://localhost:8000/api/google/callback` | must match the OAuth client exactly |
| `FRONTEND_URL` | no | `http://localhost:5173` | where users land after connecting Google |
| `CORS_ORIGINS` | no | `["http://localhost:5173"]` | browser origins allowed to call the API (a JSON list) |
| `LOG_LEVEL` | no | `INFO` | `DEBUG`, `INFO`, `WARNING` or `ERROR` |
| `RATE_LIMIT_ENABLED` | no | `true` | turn the rate limits off (the e2e tests do) |
| `LOGIN_RATE_LIMIT` | no | `10` | login attempts per minute per IP address |
| `REGISTER_RATE_LIMIT` | no | `5` | sign-ups per minute per IP address |
| `CHAT_RATE_LIMIT` | no | `30` | chat messages per minute per user |

Person 2's agent settings (LLM API key, model name) also go in `backend/.env`, with a placeholder in `.env.example`.

## Connecting Google

The app works without Google. To connect a real Google account:

1. In Google Cloud Console, create an OAuth client of type "Web application".
2. Add the redirect URI `http://localhost:8000/api/google/callback`.
3. Enable the Gmail API and the Google Calendar API.
4. Put `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` and `TOKEN_ENCRYPTION_KEY` in `backend/.env` and restart the API.
5. In the app, go to **Settings → Connect Google**.

Tokens are stored encrypted. The agent reads them with `get_google_tokens()` (see [agent-integration.md](agent-integration.md#google-access-tokens)).

## Frontend

The frontend needs no `.env`. In development, Vite forwards `/api` to the backend.

| Variable | Default | What it does |
|---|---|---|
| `API_PROXY_TARGET` | `http://127.0.0.1:8000` | where the dev server forwards `/api`, e.g. `API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev` |

## End-to-end tests

| Variable | Default | What it does |
|---|---|---|
| `E2E_DATABASE_URL` | `…@localhost:5433/personal_assistant_e2e` | the database the e2e run creates if needed and rebuilds from scratch on every run. Never point it at real data |
| `PW_CHANNEL` | `chrome` | which installed browser Playwright uses. Set it to `chromium` after `npx playwright install chromium` if Chrome isn't installed |

The e2e run starts its own API on port 8010 and Vite on port 5180, so it doesn't disturb dev servers on 8000 and 5173.

## Databases

| Database | Used by | Created by |
|---|---|---|
| `personal_assistant` | development | Docker (`POSTGRES_DB`), then `alembic upgrade head` |
| `personal_assistant_test` | `pytest` | the test setup (tables are emptied between tests) |
| `personal_assistant_e2e` | Playwright | the e2e global setup (rebuilt each run) |
