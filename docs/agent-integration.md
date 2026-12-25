# Plugging in the agent (for Person 2)

The app is finished around a **mock agent**. To use the real LangGraph agent, implement two methods and return your agent from one function. You don't need to change any routes, database code or frontend code.

The full contract, with real request and response examples, is in [api-contract.md](api-contract.md). This page is the practical how-to.

## Where it goes

- The contract lives in `backend/app/agent/interface.py`, as Pydantic models plus an `Agent` protocol.
- `backend/app/agent/__init__.py` contains `get_agent()`. Return your agent from it instead of `MockAgent()`.
- `backend/app/agent/mock.py` is a working example of the contract.

Put your code in its own package inside `backend/app/agent/` (for example `backend/app/agent/graph/`), so the two of you rarely edit the same files.

## The two calls

```python
class Agent(Protocol):
    def run(self, request: AgentRequest) -> AgentReply: ...
    def resume(self, decision: ActionDecision) -> ActionResult: ...
```

### `run`: one chat message

The app calls `run` for every message the user sends (`POST /api/agent/chat`).

`AgentRequest` gives you:

| Field | Meaning |
|---|---|
| `user` | `user_id`, `full_name`, `timezone` (IANA, e.g. `Asia/Karachi`), `memory_enabled`. Always the signed-in user |
| `conversation_id` | stable id. Use it as your LangGraph `thread_id` if you checkpoint |
| `message` | what the user just typed |
| `history` | earlier messages in this conversation, oldest first (`role`, `content`) |
| `memories` | facts the user let the assistant remember. Always empty when memory is off |

Return an `AgentReply`:

| Field | Meaning |
|---|---|
| `message` | text shown in the chat |
| `status` | `completed`, `pending_approval` or `failed` |
| `plan` | list of `PlanStep` (`description`, `status`: `done`/`waiting`/`pending`/`failed`, optional `tool`). Shown under the reply |
| `pending_approval` | a `ProposedAction(action_type, description, details)` that needs approval, or `None` |
| `new_memories` | short facts to save. The app drops them if the user turned memory off |

**The one hard rule:** `run` must never send, create, update or delete anything. Reading (search the inbox, look at the calendar) is fine. For a change, return a `pending_approval`. The app gives it an `action_id`, stores it, shows it as an approval card, and sets the conversation to `pending_approval`. A reply has at most one proposed action.

The app forgives these mistakes:

- If `run` raises, the user sees a "something went wrong" reply, the conversation is marked `failed`, and the chat keeps working.
- If you return `status="pending_approval"` without an action, the reply is stored as `failed`.
- If you return an action with another status, the reply is treated as `pending_approval`.

While `run` is working, the conversation shows as `running` (`GET /api/agent/status/{id}`), and a second message in the same conversation gets `409 agent_busy`. Long runs are fine, but a conversation stuck in `running` for more than 5 minutes is treated as stuck, and new messages are accepted again.

### `resume`: after the user decides

When the user clicks Approve or Decline (`POST /api/approvals/{action_id}/decision`), the app calls `resume` with an `ActionDecision`. It carries `action_id`, `decision` (`approved`/`declined`), `conversation_id`, `user`, `action_type` and `details`; `decision.approved` is a bool shortcut.

- If approved, carry out exactly the stored `details` (they're what the user saw), then return `ActionResult(status="success", message="Email sent to sam@example.com.", data={...})`.
- If declined, do nothing and return `status="declined"`.
- If carrying it out fails, return `status="failed"` and a message the user can understand.

The app handles everything around the call:

- It locks the action so it can be decided only once. Repeat clicks get a 409.
- It never records a declined action as executed. An approved action for which you return `declined` is recorded as `failed`.
- It adds your `message` to the conversation and returns `{status, message}` to the frontend.

If `resume` raises an exception, the action is marked failed.

If you use LangGraph `interrupt()` for the approval pause, resume your graph inside `resume()` with `Command(resume=decision.approved)` on thread `decision.conversation_id`.

## Action types the UI already displays nicely

Any `action_type` works; unknown ones are shown as JSON. These get a proper layout:

```python
# send_email
{"to": ["sam@example.com"], "cc": [], "subject": "Q3 budget", "body": "Hi Sam, ..."}

# create_calendar_event / update_calendar_event  (times are ISO 8601 with offset, in the user's timezone)
{"title": "Product launch sync", "start": "2026-12-26T10:00:00+05:00", "end": "2026-12-26T10:30:00+05:00",
 "attendees": ["ali@example.com"], "location": "Google Meet", "description": "..."}
```

`delete_calendar_event` gets a readable label too. Keep `description` to one line, such as "Send email to sam@example.com: Q3 budget". It's the card's heading.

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

Never log tokens or email bodies. The app's logs deliberately contain no request data.

## Memory

The app stores memories and passes them to you in `request.memories`. To remember something, return it in `new_memories`. You don't need your own memory store unless you want one.

## Testing your agent without the frontend

```python
from app.agent import get_agent
from app.main import app

app.dependency_overrides[get_agent] = lambda: MyAgent()
```

`backend/tests/test_agent.py` and `backend/tests/test_approvals.py` show the full flow with `TestClient`. Run all tests with `pytest` from `backend/`. The test suite always uses the mock agent (see `tests/conftest.py`), so it keeps passing, and never calls an LLM, once your agent is plugged in. Add your own tests for your agent beside them.

The LLM API key and any other settings go in `backend/.env`, with a placeholder in `backend/.env.example`. Add new packages to `backend/requirements.txt`.
