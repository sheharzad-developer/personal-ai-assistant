# The agent contract

This is the agreement between the app (Person 1: frontend, backend, database) and the AI agent (Person 2). It covers two boundaries:

1. **Frontend ↔ backend**: the HTTP calls the React app makes to talk to the assistant.
2. **Backend ↔ agent**: the Python calls the backend makes to the agent (`backend/app/agent/interface.py`).

The examples below are real responses from the mock agent.

## The flow

```
User types a message
  → POST /api/agent/chat                           backend saves it, marks the conversation "running"
      → agent.run(AgentRequest)                    agent plans, reads data, proposes a change
      ← AgentReply(status="pending_approval", pending_approval=ProposedAction)
  ← { status: "pending_approval", pending_approval: { action_id, ... } }
User reviews the card and clicks Approve or Decline
  → POST /api/approvals/{action_id}/decision       backend locks the action (decided once only)
      → agent.resume(ActionDecision)               agent carries out exactly the stored details
      ← ActionResult(status="success", message=...)
  ← { status: "success", message: "..." }
```

**Rule:** nothing that sends, creates, updates or deletes data happens before the user approves it. The agent may read (search the inbox, check the calendar) during `run`. For any change it must return a `pending_approval`.

## 1. Frontend ↔ backend

All requests need `Authorization: Bearer <token>`. The user is always the signed-in user. The API has no `user_id` field anywhere, and a `user_id` sent in a body is ignored.

### Send a message: `POST /api/agent/chat`

```json
{ "message": "Schedule a meeting with ali@example.com", "conversation_id": null }
```

Leave out `conversation_id` (or send `null`) to start a new conversation. `message` is 1–4000 characters.

Response `200`:

```json
{
  "conversation_id": "a4e062cc-ec55-41d7-8fdb-d4d5e452cf97",
  "message": "You look free tomorrow at 10:00. Shall I add “Meeting” to your calendar?",
  "status": "pending_approval",
  "plan": [
    { "description": "Check your calendar for a free slot", "status": "done", "tool": "calendar" },
    { "description": "Create the event for Saturday 26 December, 10:00", "status": "waiting", "tool": "calendar" }
  ],
  "pending_approval": {
    "action_id": "c0608603-b6bb-4838-b7d5-6677adf8eb21",
    "action_type": "create_calendar_event",
    "description": "Create calendar event “Meeting”, Saturday 26 December, 10:00",
    "details": {
      "title": "Meeting",
      "start": "2026-12-26T10:00:00+00:00",
      "end": "2026-12-26T10:30:00+00:00",
      "attendees": ["ali@example.com"],
      "location": null,
      "description": null
    },
    "conversation_id": "a4e062cc-ec55-41d7-8fdb-d4d5e452cf97",
    "status": "pending",
    "result_message": null,
    "result": null,
    "created_at": "2026-12-25T15:15:03.117601Z",
    "decided_at": null
  },
  "user_message": { "id": "…", "role": "user", "content": "Schedule a meeting with ali@example.com", "…": "…" },
  "assistant_message": { "id": "…", "role": "assistant", "content": "You look free tomorrow at 10:00. …", "…": "…" }
}
```

| Field | Meaning |
|---|---|
| `status` | `completed` (nothing to approve), `pending_approval` (see `pending_approval`) or `failed` (the agent hit an error; `message` explains) |
| `plan` | the steps, each `done`, `waiting` (needs approval), `pending` or `failed` |
| `pending_approval` | `null` unless `status` is `pending_approval`. Contains `action_id`, `action_type`, `description` and `details`, plus bookkeeping fields |
| `user_message`, `assistant_message` | the two stored messages, so the client can show them without reloading the conversation |

Errors: `409 agent_busy` if the assistant is still working on an earlier message in the same conversation; `429 rate_limited` (30 messages a minute per user by default); `404 conversation_not_found`.

### Check progress: `GET /api/agent/status/{conversation_id}`

```json
{
  "conversation_id": "a4e062cc-…",
  "status": "pending_approval",
  "pending_approvals": [ { "action_id": "c0608603-…", "action_type": "create_calendar_event", "…": "…" } ],
  "last_message": { "role": "assistant", "content": "You look free tomorrow at 10:00. …", "…": "…" },
  "updated_at": "2026-12-25T15:15:03.118959Z"
}
```

`status` is one of `idle` (no messages yet), `running`, `completed`, `pending_approval` or `failed`. `pending_approvals` is oldest first.

### Decide: `POST /api/approvals/{action_id}/decision`

```json
{ "action_id": "c0608603-b6bb-4838-b7d5-6677adf8eb21", "decision": "approved" }
```

`decision` is `approved` or `declined`. `action_id` in the body is optional; if sent, it must match the URL (`400 action_id_mismatch` otherwise).

Response `200`, the final result:

```json
{
  "status": "success",
  "message": "Added “Meeting” to your calendar. (Mock agent: nothing was actually created.)",
  "approval": { "action_id": "c0608603-…", "status": "executed", "result_message": "Added “Meeting” …", "result": { "simulated": true }, "decided_at": "2026-12-25T15:15:03.137439Z", "…": "…" },
  "assistant_message": { "role": "assistant", "content": "Added “Meeting” to your calendar. …", "status": "executed", "…": "…" }
}
```

| `status` | When | The stored approval becomes |
|---|---|---|
| `success` | approved and carried out | `executed` |
| `declined` | the user declined | `declined` |
| `failed` | approved, but carrying it out failed or the agent raised an error | `failed` |

Each action is decided exactly once. A second decision gets `409 action_already_decided`:

```json
{ "error": { "code": "action_already_decided", "message": "This action was already handled (executed)." } }
```

### Read an approval: `GET /api/approvals/{action_id}`

Returns the same approval object as `pending_approval` above. `GET /api/approvals?status=pending|decided` lists them.

## 2. Backend ↔ agent

The agent is a Python object with two methods. The backend calls it in the same process. There's no extra HTTP hop, so the agent never sees tokens or raw requests.

```python
class Agent(Protocol):
    def run(self, request: AgentRequest) -> AgentReply: ...
    def resume(self, decision: ActionDecision) -> ActionResult: ...
```

### `run(AgentRequest) -> AgentReply`

```python
AgentRequest(
    user=UserContext(user_id=UUID("…"), full_name="Dana Reyes", timezone="Asia/Karachi", memory_enabled=True),
    conversation_id=UUID("a4e062cc-…"),
    message="Schedule a meeting with ali@example.com",
    history=[HistoryMessage(role="user", content="…"), HistoryMessage(role="assistant", content="…")],
    memories=["Prefers morning meetings"],
)

AgentReply(
    message="You look free tomorrow at 10:00. Shall I add “Meeting” to your calendar?",
    status="pending_approval",                       # "completed" | "pending_approval" | "failed"
    plan=[PlanStep(description="Check your calendar for a free slot", status="done", tool="calendar"),
          PlanStep(description="Create the event …", status="waiting", tool="calendar")],
    pending_approval=ProposedAction(
        action_type="create_calendar_event",
        description="Create calendar event “Meeting”, Saturday 26 December, 10:00",
        details={"title": "Meeting", "start": "2026-12-26T10:00:00+05:00", "end": "2026-12-26T10:30:00+05:00",
                 "attendees": ["ali@example.com"]},
    ),
    new_memories=[],
)
```

The backend assigns the `action_id`. The agent never makes one up.

How the backend handles edge cases:

- A reply with a `pending_approval` is stored as `pending_approval`, whatever `status` says.
- A reply with `status="pending_approval"` but no action is stored as `failed`.
- If `run` raises, the user sees a friendly error reply and the conversation is marked `failed`.

### `resume(ActionDecision) -> ActionResult`

```python
ActionDecision(
    action_id=UUID("c0608603-…"),
    decision="approved",                             # "approved" | "declined"; .approved is a bool shortcut
    conversation_id=UUID("a4e062cc-…"),
    user=UserContext(…),
    action_type="create_calendar_event",
    details={…},                                     # exactly what the user saw: carry out these
)

ActionResult(status="success", message="Your calendar event was created successfully.", data={"event_id": "…"})
```

`status` is `success`, `failed` or `declined`. `message` is shown to the user. `data` is stored but not shown.

The backend's guarantees:

- `resume` is called at most once per action.
- A declined decision is always recorded as `declined`.
- An approved action for which the agent returns `declined` is recorded as `failed`, never as executed.
- If `resume` raises, the action is marked `failed`.

## Action types

Any `action_type` works: the approval card shows unknown ones with their `details` as formatted JSON. These have a dedicated layout:

| `action_type` | `details` |
|---|---|
| `send_email` | `to` (list), `cc` (list), `subject`, `body` |
| `create_calendar_event`, `update_calendar_event` | `title`, `start`, `end` (ISO 8601 with offset, in the user's timezone), `attendees` (list), `location`, `description` |

`delete_calendar_event` has a readable label ("Delete calendar event"), and its details show as JSON.

Changes to this contract need agreement from both sides. Update this file, `interface.py`, and the frontend types in `frontend/src/api/types.ts` together.
