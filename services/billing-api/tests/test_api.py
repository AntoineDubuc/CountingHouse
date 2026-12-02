def test_healthz(client):
    assert client.get("/healthz").json() == {"status": "ok"}


def test_create_and_get_customer(client):
    resp = client.post("/customers", json={"name": "Acme Dental", "email": "ap@acme-dental.example"})
    assert resp.status_code == 201
    customer_id = resp.json()["id"]
    assert client.get(f"/customers/{customer_id}").json()["name"] == "Acme Dental"


def test_create_plan_rejects_duplicate_code(client):
    body = {"code": "starter-m", "name": "Starter", "interval": "month", "unit_amount_cents": 4900}
    assert client.post("/plans", json=body).status_code == 201
    assert client.post("/plans", json=body).status_code == 409


def test_list_customer_subscriptions_includes_plan(client):
    customer_id = client.post("/customers", json={"name": "Acme Dental", "email": "ap@acme-dental.example"}).json()["id"]
    client.post("/plans", json={"code": "team-m", "name": "Team (monthly)", "interval": "month", "unit_amount_cents": 4900})
    resp = client.post("/subscriptions", json={"customer_id": customer_id, "plan_code": "team-m", "quantity": 3, "start_on": "2026-11-09"})
    assert resp.status_code == 201
    subs = client.get(f"/customers/{customer_id}/subscriptions").json()
    assert len(subs) == 1
    assert subs[0]["quantity"] == 3
    assert subs[0]["current_period_end"] == "2026-12-09"
    assert subs[0]["plan"]["name"] == "Team (monthly)"


def test_list_subscriptions_unknown_customer(client):
    assert client.get("/customers/999/subscriptions").status_code == 404
