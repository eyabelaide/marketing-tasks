import pytest # type: ignore
from app import app, run


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_campaign_and_task_lifecycle(client):
    client.post("/campaigns", data={"name": "CI Test Campaign"})
    assert b"CI Test Campaign" in client.get("/").data
    cid = run("SELECT id FROM campaigns WHERE name=%s", ("CI Test Campaign",), fetch=True)[0][0]

    client.post(f"/campaigns/{cid}/tasks", data={"title": "Write brief"})
    tid = run("SELECT id FROM tasks WHERE campaign_id=%s", (cid,), fetch=True)[0][0]

    client.post(f"/tasks/{tid}/toggle")
    assert run("SELECT done FROM tasks WHERE id=%s", (tid,), fetch=True)[0][0] is True

    client.post(f"/tasks/{tid}/delete")
    assert run("SELECT COUNT(*) FROM tasks WHERE id=%s", (tid,), fetch=True)[0][0] == 0

    client.post(f"/campaigns/{cid}/delete")
    assert b"CI Test Campaign" not in client.get("/").data