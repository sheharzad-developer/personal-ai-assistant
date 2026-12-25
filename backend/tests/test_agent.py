"""POST /api/agent/chat and GET /api/agent/status: the app's side of the agent contract."""

import threading

from app.agent import get_agent
from app.agent.interface import AgentReply, ProposedAction
from app.agent.mock import MockAgent
from app.main import app


class RecordingAgent(MockAgent):
    """The mock agent, but it keeps every request it receives."""

    def __init__(self):
        self.requests = []

    def run(self, request):
        self.requests.append(request)
        return super().run(request)


class BrokenAgent:
    def run(self, request):
        raise RuntimeError("The language model is down")

    def resume(self, decision):
        raise RuntimeError("The language model is down")


class FixedReplyAgent(MockAgent):
    def __init__(self, reply):
        self.reply = reply

    def run(self, request):
        return self.reply


def chat(client, headers, message, conversation_id=None):
    payload = {"message": message} if conversation_id is None else {"message": message, "conversation_id": conversation_id}
    return client.post("/api/agent/chat", json=payload, headers=headers)


def test_the_first_message_starts_a_conversation(client, auth):
    response = chat(client, auth, "Hello there")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["message"] == body["assistant_message"]["content"]
    assert body["pending_approval"] is None
    assert body["user_message"]["content"] == "Hello there"
    assert isinstance(body["plan"], list)

    conversations = client.get("/api/conversations", headers=auth).json()
    assert [(c["id"], c["title"], c["agent_status"]) for c in conversations] == [
        (body["conversation_id"], "Hello there", "completed")
    ]


def test_follow_ups_stay_in_the_same_conversation(client, auth):
    first = chat(client, auth, "Hello").json()
    chat(client, auth, "Hello again", first["conversation_id"])
    messages = client.get(f"/api/conversations/{first['conversation_id']}", headers=auth).json()["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "user", "assistant"]
    assert [m["content"] for m in messages if m["role"] == "user"] == ["Hello", "Hello again"]


def test_an_email_request_returns_a_pending_approval(client, auth):
    body = chat(client, auth, "Send an email to sam@example.com about the Q3 budget").json()
    assert body["status"] == "pending_approval"
    assert body["plan"][-1]["status"] == "waiting"
    approval = body["pending_approval"]
    assert approval["action_type"] == "send_email"
    assert approval["description"].startswith("Send email to sam@example.com")
    assert approval["status"] == "pending"
    assert approval["details"] == {
        "to": ["sam@example.com"],
        "cc": [],
        "subject": "The Q3 budget",
        "body": approval["details"]["body"],
    }
    assert body["assistant_message"]["approval"]["action_id"] == approval["action_id"]
    assert [a["action_id"] for a in client.get("/api/approvals", headers=auth).json()] == [approval["action_id"]]


def test_a_meeting_request_uses_the_users_timezone(client, auth):
    client.patch("/api/users/me", json={"timezone": "Asia/Karachi"}, headers=auth)
    approval = chat(client, auth, "Schedule a meeting with ali@example.com about the launch").json()["pending_approval"]
    assert approval["action_type"] == "create_calendar_event"
    assert approval["details"]["attendees"] == ["ali@example.com"]
    assert approval["details"]["start"].endswith("+05:00")


def test_the_agent_gets_the_signed_in_user_history_and_memories(client, auth):
    agent = RecordingAgent()
    app.dependency_overrides[get_agent] = lambda: agent
    first = chat(client, auth, "Remember that I prefer mornings").json()
    chat(client, auth, "Any news?", first["conversation_id"])

    request = agent.requests[-1]
    assert [m.content for m in request.history] == ["Remember that I prefer mornings", "Got it, I'll remember: I prefer mornings"]
    assert request.memories == ["I prefer mornings"]
    assert request.user.full_name == "Test User"
    assert str(request.user_id) == client.get("/api/users/me", headers=auth).json()["id"]


def test_a_user_id_in_the_request_is_ignored(client, register):
    alice, bob = register(), register()
    agent = RecordingAgent()
    app.dependency_overrides[get_agent] = lambda: agent
    bob_id = client.get("/api/users/me", headers=bob).json()["id"]
    client.post("/api/agent/chat", json={"message": "Hi", "user_id": bob_id}, headers=alice)
    assert str(agent.requests[0].user_id) != bob_id


def test_an_agent_crash_becomes_a_failed_reply(client, auth):
    app.dependency_overrides[get_agent] = lambda: BrokenAgent()
    body = chat(client, auth, "Hi").json()
    assert body["status"] == "failed"
    assert "something went wrong" in body["message"].lower()
    status = client.get(f"/api/agent/status/{body['conversation_id']}", headers=auth).json()
    assert status["status"] == "failed"


def test_a_pending_status_without_an_action_is_treated_as_failed(client, auth):
    app.dependency_overrides[get_agent] = lambda: FixedReplyAgent(AgentReply(message="Approve?", status="pending_approval"))
    assert chat(client, auth, "Hi").json()["status"] == "failed"


def test_an_action_makes_the_reply_pending_whatever_status_the_agent_reports(client, auth):
    reply = AgentReply(
        message="Done!",
        status="completed",
        pending_approval=ProposedAction(action_type="delete_event", description="Delete event", details={"id": "1"}),
    )
    app.dependency_overrides[get_agent] = lambda: FixedReplyAgent(reply)
    body = chat(client, auth, "Delete my meeting").json()
    assert body["status"] == "pending_approval"
    assert body["pending_approval"]["status"] == "pending"


def test_status_reports_pending_approvals(client, auth):
    body = chat(client, auth, "Send an email to sam@example.com").json()
    status = client.get(f"/api/agent/status/{body['conversation_id']}", headers=auth).json()
    assert status["status"] == "pending_approval"
    assert [a["action_id"] for a in status["pending_approvals"]] == [body["pending_approval"]["action_id"]]
    assert status["last_message"]["id"] == body["assistant_message"]["id"]


def test_status_is_running_while_the_agent_works_and_a_second_message_is_refused(client, auth):
    conversation_id = chat(client, auth, "Hello").json()["conversation_id"]
    started, release = threading.Event(), threading.Event()
    seen = {}

    class SlowAgent(MockAgent):
        def run(self, request):
            started.set()
            release.wait(5)
            return super().run(request)

    app.dependency_overrides[get_agent] = lambda: SlowAgent()
    worker = threading.Thread(target=lambda: seen.update(reply=chat(client, auth, "Take your time", conversation_id)))
    worker.start()
    try:
        assert started.wait(5)
        assert client.get(f"/api/agent/status/{conversation_id}", headers=auth).json()["status"] == "running"
        busy = chat(client, auth, "Are you there?", conversation_id)
        assert busy.status_code == 409
        assert busy.json()["error"]["code"] == "agent_busy"
    finally:
        release.set()
        worker.join(5)
    assert seen["reply"].status_code == 200
    assert client.get(f"/api/agent/status/{conversation_id}", headers=auth).json()["status"] == "completed"


def test_conversations_and_status_are_private(client, register):
    alice, bob = register(), register()
    conversation_id = chat(client, alice, "Secret").json()["conversation_id"]
    assert client.get("/api/conversations", headers=bob).json() == []
    assert client.get(f"/api/conversations/{conversation_id}", headers=bob).status_code == 404
    assert client.get(f"/api/agent/status/{conversation_id}", headers=bob).status_code == 404
    assert chat(client, bob, "Hi", conversation_id).status_code == 404
    assert client.delete(f"/api/conversations/{conversation_id}", headers=bob).status_code == 404


def test_an_empty_conversation_can_be_created_then_used(client, auth):
    created = client.post("/api/conversations", json={}, headers=auth)
    assert created.status_code == 201
    conversation = created.json()
    assert (conversation["title"], conversation["agent_status"], conversation["messages"]) == ("New conversation", "idle", [])

    chat(client, auth, "Plan my week", conversation["id"])
    detail = client.get(f"/api/conversations/{conversation['id']}", headers=auth).json()
    assert detail["title"] == "Plan my week"  # the default title is replaced by the first message
    assert len(detail["messages"]) == 2


def test_a_conversation_can_be_created_with_a_title(client, auth):
    assert client.post("/api/conversations", json={"title": "Q3 planning"}, headers=auth).json()["title"] == "Q3 planning"


def test_deleting_a_conversation_removes_its_approvals(client, auth):
    body = chat(client, auth, "Send an email to sam@example.com").json()
    assert client.delete(f"/api/conversations/{body['conversation_id']}", headers=auth).status_code == 204
    assert client.get("/api/conversations", headers=auth).json() == []
    assert client.get("/api/approvals", headers=auth).json() == []


def test_messages_are_validated(client, auth):
    assert chat(client, auth, "   ").status_code == 422
    assert chat(client, auth, "x" * 4001).status_code == 422
