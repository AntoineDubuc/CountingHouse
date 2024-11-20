from fastapi.testclient import TestClient

from stub.main import app

client = TestClient(app)
HEADERS = {"Authorization": "Bearer sk_test_local", "PayRail-Version": "2019-06-01"}


def _token(number):
    return client.post(
        "/v1/tokens", json={"card_number": number, "exp_month": 12, "exp_year": 2030, "cvc": "123"}, headers=HEADERS
    ).json()["id"]


