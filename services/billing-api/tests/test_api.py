def test_healthz(client):
    assert client.get("/healthz").json() == {"status": "ok"}


def test_create_and_get_customer(client):
    resp = client.post("/customers", json={"name": "Acme Dental", "email": "ap@acme-dental.example"})
    assert resp.status_code == 201
    customer_id = resp.json()["id"]
    assert client.get(f"/customers/{customer_id}").json()["name"] == "Acme Dental"


