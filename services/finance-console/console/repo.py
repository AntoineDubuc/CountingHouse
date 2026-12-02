"""Read-only queries against the shared billing database.

Per ADR 0002, billing-api owns these tables and other components may read
them but must not write. Postgres connections are opened read-only so a
mistake here can't change billing data. Queries stay in portable SQL; any
grouping by month happens in Python (see console.metrics).
"""
from functools import lru_cache
from typing import Optional

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine

from console import config


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    engine = create_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=5)

    @event.listens_for(engine, "connect")
    def _read_only(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")
        cursor.close()
        dbapi_connection.commit()

    return engine


SUBSCRIPTIONS_SQL = """
SELECT s.id, s.customer_id, c.name AS customer_name, s.status, s.quantity, s.current_period_start, s.current_period_end,
       s.cancel_at_period_end, s.trial_end,
       p.code AS plan_code, p.name AS plan_name, p.interval, p.unit_amount_cents, p.currency
FROM subscriptions s JOIN plans p ON p.id = s.plan_id JOIN customers c ON c.id = s.customer_id
"""

INVOICES_SQL = """
SELECT i.id, i.number, i.customer_id, c.name AS customer_name, i.status, i.currency, i.subtotal_cents,
       i.discount_cents, i.credit_applied_cents, i.tax_cents, i.total_cents, i.period_start, i.period_end,
       i.issued_at, i.due_at, i.paid_at
FROM invoices i JOIN customers c ON c.id = i.customer_id
"""

PAYMENTS_SQL = """
SELECT pm.id, pm.invoice_id, i.number AS invoice_number, i.customer_id, c.name AS customer_name,
       pm.amount_cents, pm.currency, pm.status, pm.attempt_number, pm.attempted_at, pm.failure_code,
       pm.refunded_cents, pm.source, pm.payrail_v1_charge_id
FROM payments pm JOIN invoices i ON i.id = pm.invoice_id JOIN customers c ON c.id = i.customer_id
"""


class Repo:
    def __init__(self, engine: Engine):
        self.engine = engine

    def _all(self, sql: str, **params) -> list[dict]:
        with self.engine.connect() as conn:
            return [dict(row._mapping) for row in conn.execute(text(sql), params)]

    def customers(self) -> list[dict]:
        return self._all("SELECT id, name, email, tax_rate, credit_balance_cents, currency, reseller_id, created_at FROM customers ORDER BY name")

    def customer(self, customer_id: int) -> Optional[dict]:
        rows = self._all(
            "SELECT id, name, email, tax_rate, credit_balance_cents, currency, reseller_id, created_at FROM customers WHERE id = :id",
            id=customer_id,
        )
        return rows[0] if rows else None

    def subscriptions(self, customer_id: Optional[int] = None) -> list[dict]:
        if customer_id is None:
            return self._all(SUBSCRIPTIONS_SQL + " ORDER BY s.id")
        return self._all(SUBSCRIPTIONS_SQL + " WHERE s.customer_id = :cid ORDER BY s.id DESC", cid=customer_id)

    def plans(self) -> list[dict]:
        return self._all("SELECT id, code, name, interval, unit_amount_cents, currency, active FROM plans ORDER BY unit_amount_cents")

    def invoices(self, customer_id: Optional[int] = None) -> list[dict]:
        if customer_id is None:
            return self._all(INVOICES_SQL + " ORDER BY i.issued_at DESC, i.id DESC")
        return self._all(INVOICES_SQL + " WHERE i.customer_id = :cid ORDER BY i.issued_at DESC, i.id DESC", cid=customer_id)

    def invoice(self, invoice_id: int) -> Optional[dict]:
        rows = self._all(INVOICES_SQL + " WHERE i.id = :id", id=invoice_id)
        return rows[0] if rows else None

    def invoice_lines(self, invoice_id: int) -> list[dict]:
        return self._all(
            "SELECT description, quantity, unit_amount_cents, amount_cents, proration FROM invoice_lines WHERE invoice_id = :id ORDER BY id",
            id=invoice_id,
        )

    def payments(self, customer_id: Optional[int] = None) -> list[dict]:
        if customer_id is None:
            return self._all(PAYMENTS_SQL + " ORDER BY pm.attempted_at DESC, pm.id DESC")
        return self._all(PAYMENTS_SQL + " WHERE i.customer_id = :cid ORDER BY pm.attempted_at DESC, pm.id DESC", cid=customer_id)

    def payment_method(self, customer_id: int) -> Optional[dict]:
        rows = self._all(
            "SELECT brand, last4, exp_month, exp_year FROM payment_methods WHERE customer_id = :cid AND is_default = :yes ORDER BY id DESC",
            cid=customer_id,
            yes=True,
        )
        return rows[0] if rows else None

    def credit_notes(self, customer_id: Optional[int] = None) -> list[dict]:
        sql = """
        SELECT cn.id, cn.invoice_id, i.number AS invoice_number, i.customer_id, c.name AS customer_name,
               cn.amount_cents, cn.reason, cn.memo, cn.created_by, cn.created_at
        FROM credit_notes cn JOIN invoices i ON i.id = cn.invoice_id JOIN customers c ON c.id = i.customer_id
        """
        if customer_id is None:
            return self._all(sql + " ORDER BY cn.created_at DESC")
        return self._all(sql + " WHERE i.customer_id = :cid ORDER BY cn.created_at DESC", cid=customer_id)

    def collections(self) -> list[dict]:
        return self._all(
            """
            SELECT i.id AS invoice_id, i.number, i.customer_id, c.name AS customer_name, c.email AS customer_email,
                   i.total_cents, i.currency, i.issued_at, i.due_at, d.attempts, d.reminders_sent,
                   d.last_attempt_at, d.next_attempt_on
            FROM dunning_state d JOIN invoices i ON i.id = d.invoice_id JOIN customers c ON c.id = i.customer_id
            WHERE i.status = 'open' AND d.closed = :no
            ORDER BY i.due_at
            """,
            no=False,
        )


@lru_cache
def _default_engine() -> Engine:
    return make_engine(config.DATABASE_URL)


def get_repo() -> Repo:
    return Repo(_default_engine())
