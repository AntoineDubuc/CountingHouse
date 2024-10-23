from fastapi.testclient import TestClient

from stub.main import app

client = TestClient(app)
HEADERS = {"Authorization": "Bearer sk_test_local", "PayRail-Version": "2019-06-01"}


