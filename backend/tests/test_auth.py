AYESHA = {"email": "Ayesha@Example.com", "password": "correct-horse", "full_name": "Ayesha"}


def test_health_endpoints(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health/db").json() == {"status": "ok", "database": "connected"}


def test_register_returns_a_token_and_the_user(client):
    response = client.post("/api/auth/register", json=AYESHA)
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "ayesha@example.com"
    assert body["user"]["timezone"] == "UTC"
    assert body["user"]["memory_enabled"] is True
    assert "hashed_password" not in body["user"]


def test_register_rejects_a_duplicate_email(client):
    client.post("/api/auth/register", json=AYESHA)
    response = client.post("/api/auth/register", json={**AYESHA, "email": "AYESHA@example.com"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


def test_register_validates_input(client):
    response = client.post("/api/auth/register", json={"email": "not-an-email", "password": "short", "full_name": " "})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert {detail["field"] for detail in error["details"]} == {"email", "password", "full_name"}


def test_login_then_fetch_me(client):
    client.post("/api/auth/register", json=AYESHA)
    response = client.post("/api/auth/login", json={"email": "ayesha@example.com", "password": "correct-horse"})
    assert response.status_code == 200
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    assert client.get("/api/auth/me", headers=headers).json()["full_name"] == "Ayesha"


def test_login_rejects_a_wrong_password(client):
    client.post("/api/auth/register", json=AYESHA)
    response = client.post("/api/auth/login", json={"email": "ayesha@example.com", "password": "wrong-password"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_protected_routes_need_a_valid_token(client):
    missing = client.get("/api/auth/me")
    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "not_authenticated"
    invalid = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert invalid.status_code == 401
    assert invalid.json()["error"]["code"] == "invalid_token"


def test_unknown_routes_use_the_standard_error_format(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Not Found"}}


def test_update_settings(client, auth):
    response = client.patch(
        "/api/users/me",
        json={"full_name": "New Name", "timezone": "Asia/Karachi", "memory_enabled": False},
        headers=auth,
    )
    assert response.status_code == 200
    user = response.json()
    assert (user["full_name"], user["timezone"], user["memory_enabled"]) == ("New Name", "Asia/Karachi", False)


def test_update_settings_rejects_an_unknown_timezone(client, auth):
    response = client.patch("/api/users/me", json={"timezone": "Mars/Olympus_Mons"}, headers=auth)
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "timezone"
