# API reference

Base URL: `http://127.0.0.1:8000`. All app routes are under `/api`. The interactive docs at `/docs` are generated from the code, so they always match it.

## At a glance

All routes are under `/api`.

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

## Conventions

- **Auth:** every route except register, login and the health checks needs `Authorization: Bearer <token>`. Tokens last 24 hours by default.
- **Ownership:** you only ever see and change your own data. Someone else's id returns `404`, the same as an id that doesn't exist, so ids can't be probed.
- **No `user_id` from the client:** the user always comes from the token.
- **Ids** are UUIDs. **Timestamps** are UTC, ISO 8601. **Dates** (`due_date`) are `YYYY-MM-DD`.
- **Request ids:** every response has an `X-Request-ID` header. If you send one (letters, digits, `.`, `_`, `-`, at most 64 characters), it's echoed back and logged.
- **Errors** always have this shape:

```json
{ "error": { "code": "validation_error", "message": "Some fields are missing or invalid.",
             "details": [ { "field": "message", "message": "String should have at least 1 character" } ] } }
```

`details` appears only on validation errors.

## Auth

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/api/auth/register` | `email`, `password` (8–128), `full_name` | `201` `{access_token, token_type, user}` |
| POST | `/api/auth/login` | `email`, `password` | `200` `{access_token, token_type, user}` |
| POST | `/api/auth/logout` | none | `204`. The token stops working immediately |
| GET | `/api/auth/me` | none | the signed-in user |

Register and login are rate-limited per IP address (5 and 10 a minute by default).

## Users and settings

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/api/users/me` | none | `{id, email, full_name, timezone, memory_enabled, created_at}` |
| PATCH | `/api/users/me` | any of `full_name`, `timezone` (IANA name), `memory_enabled` | the updated user |
| POST | `/api/users/me/password` | `current_password`, `new_password` | a fresh `{access_token, …}`. All older tokens stop working |
| GET | `/api/users/me/settings` | none | `{theme, default_task_priority, updated_at}` |
| PATCH | `/api/users/me/settings` | any of `theme` (`system`/`light`/`dark`), `default_task_priority` (`low`/`medium`/`high`) | the updated settings |

## Conversations

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/api/conversations` | none | list of `{id, title, agent_status, created_at, updated_at}`, most recent first |
| POST | `/api/conversations` | optional `title` (1–200) | `201` an empty conversation. Its title is replaced by the first message unless you set one |
| GET | `/api/conversations/{id}` | none | the conversation plus `messages` (oldest first, each with its `plan` and `approval`) |
| DELETE | `/api/conversations/{id}` | none | `204`. Also deletes its messages and approvals |

## Agent

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/api/agent/chat` | `message` (1–4000), optional `conversation_id` | the agent's reply. See [api-contract.md](api-contract.md) |
| GET | `/api/agent/status/{conversation_id}` | none | `{conversation_id, status, pending_approvals, last_message, updated_at}` |

Chat is rate-limited per user (30 a minute by default).

## Approvals

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/api/approvals?status=pending\|decided&limit=50` | none | pending (newest first) or decided (most recently decided first). `limit` 1–200 |
| GET | `/api/approvals/{action_id}` | none | one approval |
| POST | `/api/approvals/{action_id}/decision` | `decision` (`approved`/`declined`), optional `action_id` | `{status, message, approval, assistant_message}` |

An approval looks like `{action_id, action_type, description, details, conversation_id, status, result_message, result, created_at, decided_at}`. Its `status` is `pending`, `executed`, `declined` or `failed`.

## Tasks

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/api/tasks?status=todo\|in_progress\|done` | none | your tasks |
| POST | `/api/tasks` | `title`, optional `description`, `status`, `priority`, `due_date` | `201` the task |
| GET | `/api/tasks/{id}` | none | the task |
| PATCH | `/api/tasks/{id}` | any task fields | the updated task |
| DELETE | `/api/tasks/{id}` | none | `204` |

A task looks like `{id, title, description, status, priority, due_date, created_at, updated_at}`. New tasks default to `todo` and `medium`.

## Memory and Google

| Method | Path | Returns |
|---|---|---|
| GET | `/api/memories` | facts the assistant remembers about you |
| DELETE | `/api/memories` | `204`, forgets everything |
| DELETE | `/api/memories/{id}` | `204`, forgets one fact |
| GET | `/api/google/status` | `{configured, connected, google_email, scopes, connected_at}` |
| GET | `/api/google/connect` | `{authorization_url}`, the Google consent page to open |
| DELETE | `/api/google/connection` | `204`, disconnects Google and deletes the stored tokens |

## Health

`GET /health` returns `{"status": "ok"}` whenever the app is up. `GET /health/db` also checks the database and returns `503` if it can't reach it.

## Error codes

| Status | Code | When |
|---|---|---|
| 400 | `action_id_mismatch` | the decision body's `action_id` differs from the URL |
| 400 | `wrong_password` | the current password is wrong when changing it |
| 401 | `not_authenticated` | no token sent |
| 401 | `invalid_token` | the token is expired, signed out, or older than a password change |
| 401 | `invalid_credentials` | wrong email or password at login |
| 404 | `conversation_not_found`, `action_not_found`, `task_not_found`, `memory_not_found` | doesn't exist, or isn't yours |
| 409 | `email_taken` | registering with an email that already has an account |
| 409 | `agent_busy` | a message is sent while the assistant is still answering the previous one |
| 409 | `action_already_decided` | a second decision on the same action |
| 422 | `validation_error` | a field is missing or invalid (see `details`) |
| 429 | `rate_limited` | too many requests. The `Retry-After` header says how many seconds to wait |
| 500 | `internal_error` | an unexpected error. The server logs the details; the response doesn't include them |
| 503 | `database_unavailable`, `google_not_configured` | the database is down, or Google keys aren't set |
