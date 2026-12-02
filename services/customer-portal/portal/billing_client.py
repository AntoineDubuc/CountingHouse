from typing import Optional

import httpx

from portal import config


class BillingError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


class BillingClient:
    def __init__(self, base_url: Optional[str] = None, transport: Optional[httpx.BaseTransport] = None):
        self._client = httpx.Client(base_url=base_url or config.BILLING_API_URL, timeout=20, transport=transport)

    def _check(self, resp: httpx.Response) -> dict | list:
        if resp.status_code >= 400:
            try:
                detail = resp.json().get("detail", resp.text)
            except ValueError:
                detail = resp.text
            raise BillingError(resp.status_code, str(detail))
        return resp.json()

    def customer(self, customer_id: int) -> dict:
        return self._check(self._client.get(f"/customers/{customer_id}"))

    def invoices(self, customer_id: int) -> list[dict]:
        return self._check(self._client.get(f"/customers/{customer_id}/invoices"))

    def invoice(self, invoice_id: int) -> dict:
        return self._check(self._client.get(f"/invoices/{invoice_id}"))

    def subscriptions(self, customer_id: int) -> list[dict]:
        return self._check(self._client.get(f"/customers/{customer_id}/subscriptions"))

    def plans(self) -> list[dict]:
        return self._check(self._client.get("/plans"))

    def pay(self, invoice_id: int) -> dict:
        return self._check(self._client.post(f"/invoices/{invoice_id}/pay"))

    def payment_method(self, customer_id: int) -> Optional[dict]:
        try:
            return self._check(self._client.get(f"/customers/{customer_id}/payment-method"))
        except BillingError as exc:
            if exc.status == 404:
                return None
            raise

    def update_card(self, customer_id: int, card: dict) -> dict:
        return self._check(self._client.put(f"/customers/{customer_id}/payment-method", json=card))


def get_billing() -> BillingClient:
    return BillingClient()
