def remember(client, headers, text):
    return client.post("/api/chat", json={"message": text}, headers=headers).json()


def test_remembered_facts_can_be_listed_and_deleted(client, auth):
    remember(client, auth, "Remember that I prefer morning meetings")
    remember(client, auth, "Remember my manager is Sara")

    memories = client.get("/api/memories", headers=auth).json()
    assert [m["content"] for m in memories] == ["my manager is Sara", "I prefer morning meetings"]  # newest first

    assert client.delete(f"/api/memories/{memories[0]['id']}", headers=auth).status_code == 204
    assert [m["content"] for m in client.get("/api/memories", headers=auth).json()] == ["I prefer morning meetings"]

    assert client.delete("/api/memories", headers=auth).status_code == 204
    assert client.get("/api/memories", headers=auth).json() == []


def test_nothing_is_saved_when_memory_is_off(client, auth):
    client.patch("/api/users/me", json={"memory_enabled": False}, headers=auth)
    body = remember(client, auth, "Remember that I like green tea")
    assert "turned off" in body["reply"]["content"]
    assert client.get("/api/memories", headers=auth).json() == []


def test_memories_are_private(client, register):
    alice, bob = register(), register()
    remember(client, alice, "Remember that I like green tea")
    memory_id = client.get("/api/memories", headers=alice).json()[0]["id"]
    assert client.get("/api/memories", headers=bob).json() == []
    assert client.delete(f"/api/memories/{memory_id}", headers=bob).status_code == 404
