def test_create_list_update_and_delete_a_task(client, auth):
    created = client.post(
        "/api/tasks", json={"title": "  Prepare slides  ", "due_date": "2027-01-10", "priority": "high"}, headers=auth
    )
    assert created.status_code == 201
    task = created.json()
    assert task["title"] == "Prepare slides"
    assert task["status"] == "todo"

    assert [t["id"] for t in client.get("/api/tasks", headers=auth).json()] == [task["id"]]

    updated = client.patch(f"/api/tasks/{task['id']}", json={"status": "done", "due_date": None}, headers=auth)
    assert updated.status_code == 200
    assert updated.json()["status"] == "done"
    assert updated.json()["due_date"] is None
    assert updated.json()["priority"] == "high"  # fields not sent stay the same

    assert [t["id"] for t in client.get("/api/tasks?status=done", headers=auth).json()] == [task["id"]]
    assert client.get("/api/tasks?status=todo", headers=auth).json() == []

    assert client.delete(f"/api/tasks/{task['id']}", headers=auth).status_code == 204
    missing = client.get(f"/api/tasks/{task['id']}", headers=auth)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "task_not_found"


def test_tasks_with_a_due_date_come_first(client, auth):
    client.post("/api/tasks", json={"title": "No date"}, headers=auth)
    client.post("/api/tasks", json={"title": "Later", "due_date": "2027-03-01"}, headers=auth)
    client.post("/api/tasks", json={"title": "Sooner", "due_date": "2027-02-01"}, headers=auth)
    assert [t["title"] for t in client.get("/api/tasks", headers=auth).json()] == ["Sooner", "Later", "No date"]


def test_users_only_see_and_change_their_own_tasks(client, register):
    alice, bob = register("Alice"), register("Bob")
    task = client.post("/api/tasks", json={"title": "Alice's task"}, headers=alice).json()
    assert client.get("/api/tasks", headers=bob).json() == []
    assert client.get(f"/api/tasks/{task['id']}", headers=bob).status_code == 404
    assert client.patch(f"/api/tasks/{task['id']}", json={"title": "Bob was here"}, headers=bob).status_code == 404
    assert client.delete(f"/api/tasks/{task['id']}", headers=bob).status_code == 404
    assert client.get(f"/api/tasks/{task['id']}", headers=alice).json()["title"] == "Alice's task"


def test_task_input_is_validated(client, auth):
    assert client.post("/api/tasks", json={"title": "   "}, headers=auth).status_code == 422
    assert client.post("/api/tasks", json={"title": "Plan", "status": "someday"}, headers=auth).status_code == 422
    task = client.post("/api/tasks", json={"title": "Plan"}, headers=auth).json()
    assert client.patch(f"/api/tasks/{task['id']}", json={"title": None}, headers=auth).status_code == 422
