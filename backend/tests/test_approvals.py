from app.agent import get_agent
from app.agent.mock import MockAgent
from app.main import app


class SpyAgent(MockAgent):
    """The mock agent, but it records every decision it is asked to carry out."""

    def __init__(self):
        self.decisions = []

    def resume(self, decision):
        self.decisions.append(decision)
        return super().resume(decision)


class FailingAgent(MockAgent):
    def resume(self, decision):
        raise RuntimeError("Gmail is down")


def propose_email(client, headers):
    response = client.post(
        "/api/chat", json={"message": "Send an email to sam@example.com about lunch"}, headers=headers
    )
    return response.json()


def test_approving_runs_the_action_and_reports_back(client, auth):
    chat = propose_email(client, auth)
    action_id = chat["reply"]["action"]["id"]

    response = client.post(f"/api/approvals/{action_id}", json={"decision": "approved"}, headers=auth)
    assert response.status_code == 200
    body = response.json()
    assert body["action"]["status"] == "executed"
    assert body["action"]["outcome_message"].startswith("Email sent to sam@example.com")
    assert body["action"]["decided_at"] is not None
    assert (body["message"]["role"], body["message"]["status"]) == ("assistant", "executed")

    messages = client.get(f"/api/conversations/{chat['conversation_id']}", headers=auth).json()["messages"]
    assert messages[1]["action"]["status"] == "executed"
    assert messages[-1]["content"] == body["action"]["outcome_message"]
    assert client.get("/api/approvals", headers=auth).json() == []
    assert [a["id"] for a in client.get("/api/approvals?status=decided", headers=auth).json()] == [action_id]


def test_declining_never_runs_the_action(client, auth):
    agent = SpyAgent()
    app.dependency_overrides[get_agent] = lambda: agent
    action_id = propose_email(client, auth)["reply"]["action"]["id"]

    body = client.post(f"/api/approvals/{action_id}", json={"decision": "declined"}, headers=auth).json()
    assert body["action"]["status"] == "declined"
    assert [decision.approved for decision in agent.decisions] == [False]


def test_an_action_can_only_be_decided_once(client, auth):
    action_id = propose_email(client, auth)["reply"]["action"]["id"]
    assert client.post(f"/api/approvals/{action_id}", json={"decision": "approved"}, headers=auth).status_code == 200
    again = client.post(f"/api/approvals/{action_id}", json={"decision": "approved"}, headers=auth)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "action_already_decided"


def test_a_failed_action_is_recorded_and_not_retried(client, auth):
    action_id = propose_email(client, auth)["reply"]["action"]["id"]
    app.dependency_overrides[get_agent] = lambda: FailingAgent()

    body = client.post(f"/api/approvals/{action_id}", json={"decision": "approved"}, headers=auth).json()
    assert body["action"]["status"] == "failed"
    assert client.post(f"/api/approvals/{action_id}", json={"decision": "approved"}, headers=auth).status_code == 409


def test_other_users_cannot_decide_my_actions(client, register):
    alice, bob = register(), register()
    action_id = propose_email(client, alice)["reply"]["action"]["id"]
    response = client.post(f"/api/approvals/{action_id}", json={"decision": "approved"}, headers=bob)
    assert response.status_code == 404
    assert client.get("/api/approvals", headers=alice).json()[0]["status"] == "pending"


def test_the_decision_must_be_approved_or_declined(client, auth):
    action_id = propose_email(client, auth)["reply"]["action"]["id"]
    assert client.post(f"/api/approvals/{action_id}", json={"decision": "maybe"}, headers=auth).status_code == 422
