from app.agent import get_agent
from app.agent.interface import ActionResult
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


class ClaimsSuccessAgent(MockAgent):
    """Misbehaves: reports success even when the user declined."""

    def resume(self, decision):
        return ActionResult(status="success", message="Sent!")


def propose_email(client, headers):
    response = client.post(
        "/api/agent/chat", json={"message": "Send an email to sam@example.com about lunch"}, headers=headers
    )
    return response.json()


def decide(client, headers, action_id, decision):
    return client.post(f"/api/approvals/{action_id}/decision", json={"decision": decision}, headers=headers)


def test_approving_runs_the_action_and_returns_the_final_result(client, auth):
    chat = propose_email(client, auth)
    action_id = chat["pending_approval"]["action_id"]

    response = decide(client, auth, action_id, "approved")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["message"].startswith("Email sent to sam@example.com")
    assert body["approval"]["status"] == "executed"
    assert body["approval"]["result_message"] == body["message"]
    assert body["approval"]["decided_at"] is not None
    assert (body["assistant_message"]["role"], body["assistant_message"]["status"]) == ("assistant", "executed")

    conversation = client.get(f"/api/conversations/{chat['conversation_id']}", headers=auth).json()
    assert conversation["agent_status"] == "completed"
    assert conversation["messages"][1]["approval"]["status"] == "executed"
    assert conversation["messages"][-1]["content"] == body["message"]
    assert client.get("/api/approvals", headers=auth).json() == []
    assert [a["action_id"] for a in client.get("/api/approvals?status=decided", headers=auth).json()] == [action_id]


def test_one_approval_can_be_fetched(client, auth):
    approval = propose_email(client, auth)["pending_approval"]
    fetched = client.get(f"/api/approvals/{approval['action_id']}", headers=auth)
    assert fetched.status_code == 200
    assert fetched.json() == approval


def test_declining_never_runs_the_action(client, auth):
    agent = SpyAgent()
    app.dependency_overrides[get_agent] = lambda: agent
    action_id = propose_email(client, auth)["pending_approval"]["action_id"]

    body = decide(client, auth, action_id, "declined").json()
    assert body["status"] == "declined"
    assert body["approval"]["status"] == "declined"
    assert [(d.decision, d.approved) for d in agent.decisions] == [("declined", False)]


def test_a_declined_action_is_never_recorded_as_executed(client, auth):
    action_id = propose_email(client, auth)["pending_approval"]["action_id"]
    app.dependency_overrides[get_agent] = lambda: ClaimsSuccessAgent()
    body = decide(client, auth, action_id, "declined").json()
    assert (body["status"], body["approval"]["status"]) == ("declined", "declined")


def test_the_agent_gets_exactly_the_stored_details(client, auth):
    agent = SpyAgent()
    app.dependency_overrides[get_agent] = lambda: agent
    approval = propose_email(client, auth)["pending_approval"]
    decide(client, auth, approval["action_id"], "approved")
    assert agent.decisions[0].details == approval["details"]
    assert agent.decisions[0].action_type == "send_email"


def test_an_action_can_only_be_decided_once(client, auth):
    action_id = propose_email(client, auth)["pending_approval"]["action_id"]
    assert decide(client, auth, action_id, "approved").status_code == 200
    again = decide(client, auth, action_id, "approved")
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "action_already_decided"


def test_a_failed_action_is_recorded_and_not_retried(client, auth):
    chat = propose_email(client, auth)
    action_id = chat["pending_approval"]["action_id"]
    app.dependency_overrides[get_agent] = lambda: FailingAgent()

    body = decide(client, auth, action_id, "approved").json()
    assert (body["status"], body["approval"]["status"]) == ("failed", "failed")
    assert client.get(f"/api/agent/status/{chat['conversation_id']}", headers=auth).json()["status"] == "failed"
    assert decide(client, auth, action_id, "approved").status_code == 409


def test_status_stays_pending_while_other_approvals_wait(client, auth):
    first = propose_email(client, auth)
    client.post(
        "/api/agent/chat",
        json={"message": "Send an email to ali@example.com", "conversation_id": first["conversation_id"]},
        headers=auth,
    )
    decide(client, auth, first["pending_approval"]["action_id"], "approved")
    status = client.get(f"/api/agent/status/{first['conversation_id']}", headers=auth).json()
    assert status["status"] == "pending_approval"
    assert len(status["pending_approvals"]) == 1


def test_other_users_cannot_see_or_decide_my_actions(client, register):
    alice, bob = register(), register()
    action_id = propose_email(client, alice)["pending_approval"]["action_id"]
    assert client.get(f"/api/approvals/{action_id}", headers=bob).status_code == 404
    assert decide(client, bob, action_id, "approved").status_code == 404
    assert client.get("/api/approvals", headers=bob).json() == []
    assert client.get("/api/approvals", headers=alice).json()[0]["status"] == "pending"


def test_the_decision_is_validated(client, auth):
    action_id = propose_email(client, auth)["pending_approval"]["action_id"]
    assert decide(client, auth, action_id, "maybe").status_code == 422


def test_an_action_id_in_the_body_must_match_the_url(client, auth):
    first = propose_email(client, auth)["pending_approval"]["action_id"]
    second = propose_email(client, auth)["pending_approval"]["action_id"]
    mismatch = client.post(
        f"/api/approvals/{first}/decision", json={"decision": "approved", "action_id": second}, headers=auth
    )
    assert mismatch.status_code == 400
    assert mismatch.json()["error"]["code"] == "action_id_mismatch"
    matching = client.post(f"/api/approvals/{first}/decision", json={"decision": "approved", "action_id": first}, headers=auth)
    assert matching.status_code == 200
