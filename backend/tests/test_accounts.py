"""Logout, password changes, settings, rate limiting and request ids."""

from app.core.config import settings

PASSWORD = "correct-horse"


def login(client, email, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def email_of(client, headers):
    return client.get("/api/users/me", headers=headers).json()["email"]


def test_users_me(client, auth):
    me = client.get("/api/users/me", headers=auth)
    assert me.status_code == 200
    assert me.json() == client.get("/api/auth/me", headers=auth).json()


def test_logout_ends_the_session_on_the_server(client, auth):
    assert client.post("/api/auth/logout", headers=auth).status_code == 204
    after = client.get("/api/users/me", headers=auth)
    assert after.status_code == 401
    assert after.json()["error"]["code"] == "invalid_token"


def test_logout_only_ends_that_session(client, auth):
    other = {"Authorization": f"Bearer {login(client, email_of(client, auth)).json()['access_token']}"}
    client.post("/api/auth/logout", headers=auth)
    assert client.get("/api/users/me", headers=other).status_code == 200


def test_logout_needs_a_session(client):
    assert client.post("/api/auth/logout").status_code == 401


def test_changing_the_password_signs_out_other_sessions(client, auth):
    email = email_of(client, auth)
    response = client.post(
        "/api/users/me/password", json={"current_password": PASSWORD, "new_password": "new-battery-staple"}, headers=auth
    )
    assert response.status_code == 200
    fresh = {"Authorization": f"Bearer {response.json()['access_token']}"}

    assert client.get("/api/users/me", headers=auth).status_code == 401
    assert client.get("/api/users/me", headers=fresh).status_code == 200
    assert login(client, email).status_code == 401
    assert login(client, email, "new-battery-staple").status_code == 200


def test_changing_the_password_needs_the_current_one(client, auth):
    response = client.post(
        "/api/users/me/password", json={"current_password": "wrong", "new_password": "new-battery-staple"}, headers=auth
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "wrong_password"
    short = client.post("/api/users/me/password", json={"current_password": PASSWORD, "new_password": "short"}, headers=auth)
    assert short.status_code == 422


def test_settings_have_defaults_and_can_be_changed(client, auth):
    defaults = client.get("/api/users/me/settings", headers=auth).json()
    assert (defaults["theme"], defaults["default_task_priority"]) == ("system", "medium")

    updated = client.patch("/api/users/me/settings", json={"theme": "dark"}, headers=auth).json()
    assert (updated["theme"], updated["default_task_priority"]) == ("dark", "medium")
    assert client.get("/api/users/me/settings", headers=auth).json()["theme"] == "dark"
    assert client.patch("/api/users/me/settings", json={"theme": "purple"}, headers=auth).status_code == 422


def test_settings_are_per_user(client, register):
    alice, bob = register(), register()
    client.patch("/api/users/me/settings", json={"theme": "dark"}, headers=alice)
    assert client.get("/api/users/me/settings", headers=bob).json()["theme"] == "system"


def test_login_is_rate_limited(client, auth):
    email = email_of(client, auth)
    for _ in range(settings.login_rate_limit):
        assert login(client, email, "wrong-password").status_code == 401
    blocked = login(client, email)  # even the right password, until the window passes
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"
    assert int(blocked.headers["Retry-After"]) > 0


def test_responses_carry_a_request_id(client):
    response = client.get("/health")
    assert len(response.headers["X-Request-ID"]) >= 8
    echoed = client.get("/health", headers={"X-Request-ID": "trace-123"})
    assert echoed.headers["X-Request-ID"] == "trace-123"
    unsafe = client.get("/health", headers={"X-Request-ID": "bad id\nwith newline"})
    assert unsafe.headers["X-Request-ID"] != "bad id\nwith newline"


def test_passwords_and_tokens_are_not_logged(client, caplog):
    caplog.set_level("DEBUG")
    response = client.post(
        "/api/auth/register",
        json={"email": "logcheck@example.com", "password": "super-secret-pass", "full_name": "Log Check"},
    )
    token = response.json()["access_token"]
    client.get("/api/users/me?debug=1", headers={"Authorization": f"Bearer {token}"})
    logged = caplog.text
    assert "POST /api/auth/register 201" in logged
    assert "super-secret-pass" not in logged
    assert token not in logged
    assert "debug=1" not in logged
