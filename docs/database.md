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
    conversations ||--o{ messages : contains
    conversations ||--o{ pending_actions : proposes
    pending_actions |o--o{ messages : "shown in"
```

| Table | What it holds | Key columns |
|---|---|---|
| `users` | Accounts | `email` (unique), `hashed_password` (Argon2), `full_name`, `timezone`, `memory_enabled` |
| `conversations` | Chat threads | `user_id`, `title` (from the first message), `updated_at` (sorts the list) |
| `messages` | Chat messages | `conversation_id`, `role` (`user`/`assistant`), `content`, `plan` (JSON steps), `status`, `action_id` (the approval it proposed, if any) |
| `pending_actions` | Actions waiting for or past approval | `type`, `summary`, `details` (JSON), `status` (`pending`/`executed`/`declined`/`failed`), `outcome_message`, `result` (JSON), `decided_at` |
| `tasks` | To-do items | `title`, `description`, `status` (`todo`/`in_progress`/`done`), `priority` (`low`/`medium`/`high`), `due_date` |
| `memories` | Facts the assistant may remember | `user_id`, `content` |
| `google_credentials` | One Google connection per user | `google_email`, `scopes`, `encrypted_access_token`, `encrypted_refresh_token` (Fernet), `expires_at` |

If a message's approval is deleted, its `action_id` is set to null; the message stays.
