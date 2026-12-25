# Database

PostgreSQL 17 (Docker, host port 5433). The schema is managed by Alembic (`backend/migrations/`); the models are in `backend/app/models/`.

All ids are UUIDs and all timestamps are UTC. Deleting a user deletes everything they own. Deleting a conversation also deletes its messages and approvals.

```mermaid
erDiagram
    users ||--o{ conversations : has
    users ||--o{ tasks : has
    users ||--o{ pending_actions : decides
    users ||--o{ memories : has
    users ||--o| google_credentials : connects
    users ||--o| user_settings : has
    users ||--o{ revoked_tokens : "signed out"
    conversations ||--o{ messages : contains
    conversations ||--o{ pending_actions : proposes
    pending_actions |o--o{ messages : "shown in"
```

| Table | What it holds | Key columns |
|---|---|---|
| `users` | Accounts | `email` (unique), `hashed_password` (Argon2), `full_name`, `timezone`, `memory_enabled`, `password_changed_at` (older tokens stop working) |
| `user_settings` | App preferences, one row per user | `user_id` (primary key), `theme` (`system`/`light`/`dark`), `default_task_priority` (`low`/`medium`/`high`) |
| `conversations` | Chat threads | `user_id`, `title` (from the first message), `agent_status` (`idle`/`running`/`completed`/`pending_approval`/`failed`), `updated_at` (sorts the list) |
| `messages` | Chat messages | `conversation_id`, `role` (`user`/`assistant`), `content`, `plan` (JSON steps), `status`, `action_id` (the approval it proposed, if any) |
| `pending_actions` | Actions waiting for or past approval | `action_type`, `description`, `details` (JSON, exactly what the user approves), `status` (`pending`/`executed`/`declined`/`failed`), `result_message`, `result` (JSON), `decided_at` |
| `tasks` | To-do items | `title`, `description`, `status` (`todo`/`in_progress`/`done`), `priority` (`low`/`medium`/`high`), `due_date` |
| `memories` | Facts the assistant may remember | `user_id`, `content` |
| `google_credentials` | One Google connection per user | `google_email`, `scopes`, `encrypted_access_token`, `encrypted_refresh_token` (Fernet), `expires_at` |
| `revoked_tokens` | Signed-out tokens, until they would have expired | `token_id` (the JWT `jti`), `user_id`, `expires_at`. Expired rows are removed at the next sign-out |

If a message's approval is deleted, its `action_id` is set to null; the message stays.

The `user_settings` row is created at registration, or the first time the settings are read for older accounts.

## Migrations

| Revision | What it does |
|---|---|
| `3a9db6f701da` | Initial schema |
| `c6251c014cc0` | Renames columns to the contract's names (`type` → `action_type`, `summary` → `description`, `outcome_message` → `result_message`), renames `create_event` → `create_calendar_event` and `awaiting_approval` → `pending_approval` in existing rows. Adds `user_settings`, `revoked_tokens`, `conversations.agent_status` and `users.password_changed_at` |

Apply with `alembic upgrade head` from `backend/`. Every migration can be rolled back with `alembic downgrade -1`.

After adding or changing a model (and importing it in `backend/app/models/__init__.py`):

```bash
alembic revision --autogenerate -m "describe the change"
```

Read the generated file before applying it: autogenerate writes a rename as drop-and-add, which loses data. Change it to `op.alter_column(..., new_column_name=...)`. Then run `alembic check`, which should report no differences.
