from fastapi.testclient import TestClient

from stub.main import app

client = TestClient(app)
HEADERS = {"Authorization": "Bearer sk_test_local", "PayRail-Version": "2019-06-01"}


def _token(number):
    return client.post(
        "/v1/tokens", json={"card_number": number, "exp_month": 12, "exp_year": 2030, "cvc": "123"}, headers=HEADERS
    ).json()["id"]


def test_successful_charge_has_v1_id():
    resp = client.post("/v1/charges", json={"amount": 4900, "currency": "usd", "source": _token("4242424242424242")}, headers=HEADERS)
    assert resp.json()["status"] == "succeeded"
    assert resp.json()["id"].startswith("ch_v1_")


def test_declined_card():
    resp = client.post("/v1/charges", json={"amount": 4900, "currency": "usd", "source": _token("4000000000000002")}, headers=HEADERS)
    assert resp.status_code == 402
    assert resp.json()["error"]["code"] == "card_declined"


