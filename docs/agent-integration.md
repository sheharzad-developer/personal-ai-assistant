# Plugging in the agent

The app is finished around a **mock agent**. To use the real LangGraph agent, implement two methods and return your agent from one function. You don't need to change any routes, database code or frontend code.

## Where it goes

- The contract lives in `backend/app/agent/interface.py`, as Pydantic models plus an `Agent` protocol.
- `backend/app/agent/__init__.py` contains `get_agent()`. Return your agent from it instead of `MockAgent()`.
- `backend/app/agent/mock.py` is a working example of the contract.

Put your code in its own package inside `backend/app/agent/` (for example `backend/app/agent/graph/`), so the two of you rarely edit the same files.

## The two calls

```python
class Agent(Protocol):
    def run(self, request: AgentRequest) -> AgentReply: ...
    def resume(self, decision: ActionDecision) -> ActionOutcome: ...
```

### `run`: one chat message

The app calls `run` for every message the user sends (`POST /api/chat`).

`AgentRequest` gives you:

| Field | Meaning |
|---|---|
| `user` | `user_id`, `full_name`, `timezone` (IANA, e.g. `Asia/Karachi`), `memory_enabled` |
| `conversation_id` | stable id. Use it as your LangGraph `thread_id` if you checkpoint |
| `message` | what the user just typed |
| `history` | earlier messages in this conversation, oldest first (`role`, `content`) |
| `memories` | facts the user let the assistant remember. Always empty when memory is off |

Return an `AgentReply`:

| Field | Meaning |
|---|---|
| `message` | text shown in the chat |
| `status` | `completed`, `awaiting_approval` or `failed` |
| `plan` | list of steps (`description`, `status`: `done`/`waiting`/`pending`/`failed`, optional `tool`). Shown under the reply |
| `proposed_action` | an action that needs approval, or `None` |
| `new_memories` | short facts to save. The app drops them if the user turned memory off |

**The one hard rule:** `run` must never send, create, update or delete anything. Reading (search the inbox, look at the calendar) is fine. For a change, return a `proposed_action`. The app stores it, shows it as an approval card, and sets the status to `awaiting_approval`. A reply has at most one proposed action.

If `run` raises an exception, the user sees a "something went wrong" reply. The chat keeps working.

### `resume`: after the user decides

When the user clicks Approve or Decline (`POST /api/approvals/{id}`), the app calls `resume` with an `ActionDecision`. It carries `action_id`, `conversation_id`, `user`, `type`, `details` and `approved`.

- If `approved` is true, carry out exactly the stored `details` (they're what the user saw), then return `ActionOutcome(status="executed", message="Email sent to sam@example.com.", result={...})`.
- If `approved` is false, do nothing and return `status="declined"`.
- If carrying it out fails, return `status="failed"` and a message the user can understand.

The app handles everything around the call:

- It locks the action so it can be decided only once. Repeat clicks get a 409.
- It never records a declined action as executed.
- It adds your `message` to the conversation.

If `resume` raises an exception, the action is marked failed.

If you use LangGraph `interrupt()` for the approval pause, resume your graph inside `resume()` with `Command(resume=decision.approved)` on thread `decision.conversation_id`.

## Action types the UI already displays nicely

Any `type` works; unknown ones are shown as JSON. These get a proper layout:

```python
# send_email
{"to": ["sam@example.com"], "cc": [], "subject": "Q3 budget", "body": "Hi Sam, ..."}

# create_event / update_event  (times are ISO 8601 with offset, in the user's timezone)
{"title": "Product launch sync", "start": "2026-12-26T10:00:00+05:00", "end": "2026-12-26T10:30:00+05:00",
 "attendees": ["ali@example.com"], "location": "Google Meet", "description": "..."}
```

## Google access tokens

The user connects Google in Settings. The app runs the OAuth flow and stores the tokens encrypted. Read them in your tools like this:

```python
from app.core.database import SessionLocal
from app.services.google_oauth import get_google_tokens

with SessionLocal() as db:
    tokens = get_google_tokens(db, user_id)   # None if the user hasn't connected Google

# tokens.access_token, tokens.refresh_token, tokens.expires_at, tokens.scopes, tokens.google_email
```

Scopes granted: `gmail.readonly`, `gmail.send`, `calendar.events`, plus `openid email`.

The helper doesn't refresh expired access tokens. Use `google.oauth2.credentials.Credentials` with `tokens.refresh_token`, `settings.google_client_id` and `settings.google_client_secret` (from `app.core.config`), and it refreshes automatically. If a tool finds no tokens, reply asking the user to connect Google in Settings.

## Memory

The app stores memories and passes them to you in `request.memories`. To remember something, return it in `new_memories`. You don't need your own memory store unless you want one.

## Testing your agent without the frontend

```python
from app.agent import get_agent
from app.main import app

app.dependency_overrides[get_agent] = lambda: MyAgent()
```

`backend/tests/test_chat.py` and `backend/tests/test_approvals.py` show the full flow with `TestClient`. Run all tests with `pytest` from `backend/`.

The LLM API key and any other settings go in `backend/.env`, with a placeholder in `backend/.env.example`. Add new packages to `backend/requirements.txt`.
