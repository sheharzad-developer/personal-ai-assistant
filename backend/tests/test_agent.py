from app.agent import get_agent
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


def test_the_first_message_starts_a_conversation(client, auth):
    response = client.post("/api/chat", json={"message": "Hello there"}, headers=auth)
    assert response.status_code == 200
    body = response.json()
    assert body["user_message"]["content"] == "Hello there"
    assert body["reply"]["role"] == "assistant"
    assert body["reply"]["status"] == "completed"
    assert body["reply"]["action"] is None

    conversations = client.get("/api/conversations", headers=auth).json()
    assert [(c["id"], c["title"]) for c in conversations] == [(body["conversation_id"], "Hello there")]


def test_follow_ups_stay_in_the_same_conversation(client, auth):
    first = client.post("/api/chat", json={"message": "Hello"}, headers=auth).json()
    client.post("/api/chat", json={"message": "Hello again", "conversation_id": first["conversation_id"]}, headers=auth)
    messages = client.get(f"/api/conversations/{first['conversation_id']}", headers=auth).json()["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "user", "assistant"]
    assert [m["content"] for m in messages if m["role"] == "user"] == ["Hello", "Hello again"]


def test_an_email_request_waits_for_approval(client, auth):
    body = client.post(
        "/api/chat", json={"message": "Send an email to sam@example.com about the Q3 budget"}, headers=auth
    ).json()
    reply = body["reply"]
    assert reply["status"] == "awaiting_approval"
    assert reply["plan"][-1]["status"] == "waiting"
    action = reply["action"]
    assert action["type"] == "send_email"
    assert action["status"] == "pending"
    assert action["details"]["to"] == ["sam@example.com"]
    assert action["details"]["subject"] == "The Q3 budget"
    assert [a["id"] for a in client.get("/api/approvals", headers=auth).json()] == [action["id"]]


def test_a_meeting_request_uses_the_users_timezone(client, auth):
    client.patch("/api/users/me", json={"timezone": "Asia/Karachi"}, headers=auth)
    action = client.post(
        "/api/chat", json={"message": "Schedule a meeting with ali@example.com about the launch"}, headers=auth
    ).json()["reply"]["action"]
    assert action["type"] == "create_event"
    assert action["details"]["attendees"] == ["ali@example.com"]
    assert action["details"]["start"].endswith("+05:00")


def test_the_agent_receives_history_and_memories(client, auth):
    agent = RecordingAgent()
    app.dependency_overrides[get_agent] = lambda: agent
    first = client.post("/api/chat", json={"message": "Remember that I prefer mornings"}, headers=auth).json()
    client.post("/api/chat", json={"message": "Any news?", "conversation_id": first["conversation_id"]}, headers=auth)

    request = agent.requests[-1]
    assert [m.content for m in request.history] == ["Remember that I prefer mornings", "Got it, I'll remember: I prefer mornings"]
    assert request.memories == ["I prefer mornings"]
    assert request.user.full_name == "Test User"


def test_an_agent_crash_becomes_a_failed_reply(client, auth):
    app.dependency_overrides[get_agent] = lambda: BrokenAgent()
    body = client.post("/api/chat", json={"message": "Hi"}, headers=auth).json()
    assert body["reply"]["status"] == "failed"
    assert "something went wrong" in body["reply"]["content"].lower()


def test_conversations_are_private(client, register):
    alice, bob = register(), register()
    conversation_id = client.post("/api/chat", json={"message": "Secret"}, headers=alice).json()["conversation_id"]
    assert client.get("/api/conversations", headers=bob).json() == []
    assert client.get(f"/api/conversations/{conversation_id}", headers=bob).status_code == 404
    reply = client.post("/api/chat", json={"message": "Hi", "conversation_id": conversation_id}, headers=bob)
    assert reply.status_code == 404


def test_deleting_a_conversation_removes_its_pending_actions(client, auth):
    body = client.post("/api/chat", json={"message": "Send an email to sam@example.com"}, headers=auth).json()
    assert client.delete(f"/api/conversations/{body['conversation_id']}", headers=auth).status_code == 204
    assert client.get("/api/conversations", headers=auth).json() == []
    assert client.get("/api/approvals", headers=auth).json() == []
