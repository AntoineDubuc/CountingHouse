"""Load a year of realistic demo data. Local development and demos only.

    docker compose exec billing-api python -m app.demo_seed --reset

Creates plans, ~26 customers and their subscriptions, then replays every day
from 2025-12-01 to today through the real billing run, so invoices, payments,
failed charges, refunds, seat changes and cancellations all come from the
same code paths production uses. Afterwards it back-dates timestamps so each
invoice and payment carries the day it would have happened on.

Refuses to run unless PayRail is in test mode (key starts with ``sk_test``).
``--reset`` drops and recreates every billing table first.

The PayRail stub keeps card tokens in memory: if the stub restarts, re-run
this script or later charges fail with ``invalid_source``.
"""
import argparse
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.config import settings
from app.db import Base, SessionLocal, engine
from app.models import Customer, DunningState, Invoice, Payment

GOOD_CARD = "4242424242424242"
DECLINED_CARD = "4000000000000002"
NO_FUNDS_CARD = "4000000000009995"

PLANS = [
    ("starter-m", "Starter (monthly)", "month", 2900),
    ("starter-y", "Starter (annual)", "year", 29000),
    ("team-m", "Team (monthly)", "month", 4900),
    ("team-y", "Team (annual)", "year", 49000),
    ("plus-m", "Practice Plus (monthly)", "month", 8900),
    ("plus-y", "Practice Plus (annual)", "year", 89000),
]

REPLAY_FROM = date(2025, 12, 1)


@dataclass
class Demo:
    name: str
    domain: str
    plan: str
    seats: int
    start: date
    tax_rate: float = 0.0
    events: list[tuple] = field(default_factory=list)  # (date, action, arg)


D = date
CUSTOMERS = [
    Demo("Acme Dental", "acme-dental", "team-m", 2, D(2026, 2, 9), 0.0,
         [(D(2026, 7, 20), "seats", 3), (D(2026, 11, 12), "refund", 4900)]),
    Demo("Brightside Veterinary", "brightside-vet", "plus-m", 6, D(2025, 12, 4), 0.0825),
    Demo("Harbor Physio", "harborphysio", "starter-m", 2, D(2026, 1, 15)),
    Demo("Northgate Family Clinic", "northgate-clinic", "plus-y", 12, D(2025, 3, 18), 0.06),
    Demo("Cedar & Pine Orthodontics", "cedarpine-ortho", "team-m", 5, D(2026, 3, 2), 0.0825),
    Demo("Lumen Eye Care", "lumeneye", "team-y", 4, D(2025, 6, 23)),
    Demo("Summit Chiropractic", "summitchiro", "starter-m", 1, D(2026, 4, 11)),
    Demo("Willow Creek Pediatrics", "willowcreekpeds", "plus-m", 9, D(2026, 1, 6), 0.06,
         [(D(2026, 10, 28), "card", NO_FUNDS_CARD)]),
    Demo("Bluebird Dermatology", "bluebirdderm", "team-m", 3, D(2025, 12, 19), 0.0,
         [(D(2026, 8, 30), "cancel", None)]),
    Demo("Redwood Sports Medicine", "redwoodsportsmed", "plus-m", 7, D(2026, 5, 27), 0.0825),
    Demo("Oakline Dental Group", "oaklinedental", "plus-y", 18, D(2025, 9, 8), 0.06),
    Demo("Meadowbrook Animal Hospital", "meadowbrook-ah", "team-m", 6, D(2026, 2, 24), 0.0,
         [(D(2026, 6, 10), "credit", 4900)]),
    Demo("Seaside Smiles", "seasidesmiles", "starter-m", 2, D(2026, 6, 3), 0.0,
         [(D(2026, 9, 25), "card", DECLINED_CARD)]),
    Demo("Granite Peak Podiatry", "granitepeakpod", "team-m", 2, D(2026, 7, 14)),
    Demo("Riverbend Hearing", "riverbendhearing", "starter-y", 3, D(2025, 11, 20)),
    Demo("Maple Street Counseling", "maplestreetcounsel", "starter-m", 4, D(2026, 3, 16), 0.0,
         [(D(2026, 11, 25), "cancel", None)]),
    Demo("Fernhill Fertility", "fernhillfertility", "plus-m", 5, D(2026, 8, 5), 0.0825),
    Demo("Copperleaf Physical Therapy", "copperleafpt", "team-m", 4, D(2026, 9, 9)),
    Demo("Tidewater Imaging", "tidewaterimaging", "plus-m", 11, D(2025, 12, 11), 0.06,
         [(D(2026, 5, 20), "seats", 14)]),
    Demo("Juniper Wellness", "juniperwellness", "starter-m", 3, D(2026, 10, 2)),
    Demo("Kestrel Audiology", "kestrelaudiology", "team-y", 2, D(2025, 10, 28)),
    Demo("Hollowbrook Optometry", "hollowbrookoptometry", "team-m", 3, D(2026, 4, 22), 0.0,
         [(D(2026, 9, 3), "refund", 4900)]),
    Demo("Ironwood Urgent Care", "ironwoodurgentcare", "plus-m", 8, D(2026, 11, 4), 0.0825),
    Demo("Larch Valley Vet", "larchvalleyvet", "team-m", 5, D(2026, 5, 8)),
    Demo("Pinecrest Dental Arts", "pinecrestdental", "starter-m", 2, D(2026, 11, 18)),
    Demo("Saffron Skin Studio", "saffronskin", "starter-m", 1, D(2026, 2, 2), 0.0,
         [(D(2026, 6, 15), "cancel", None)]),
]


def _ok(resp, what: str):
    if resp.status_code >= 400:
        sys.exit(f"demo seed: {what} failed ({resp.status_code}): {resp.text}")
    return resp.json()


def _at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute))


def _backdate(since_invoice: int, since_payment: int, day: date) -> None:
    """Stamp rows created by today's replay with the replayed date."""
    with SessionLocal() as session:
        session.execute(
            update(Invoice)
            .where(Invoice.id > since_invoice)
            .values(issued_at=_at(day, 6), due_at=_at(day + timedelta(days=settings.invoice_due_days), 6))
        )
        session.execute(update(Invoice).where(Invoice.id > since_invoice, Invoice.paid_at.is_not(None)).values(paid_at=_at(day, 6, 5)))
        session.execute(update(Payment).where(Payment.id > since_payment).values(attempted_at=_at(day, 6, 5)))
        failed = select(Payment.invoice_id).where(Payment.id > since_payment, Payment.status == "failed")
        session.execute(update(DunningState).where(DunningState.invoice_id.in_(failed)).values(last_attempt_at=_at(day, 6, 5)))
        session.commit()


def _max_ids() -> tuple[int, int]:
    with SessionLocal() as session:
        inv = session.scalar(select(Invoice.id).order_by(Invoice.id.desc()).limit(1)) or 0
        pay = session.scalar(select(Payment.id).order_by(Payment.id.desc()).limit(1)) or 0
        return inv, pay


def run(reset: bool, until: date) -> None:
    if not settings.payrail_api_key.startswith("sk_test"):
        sys.exit("demo seed: refusing to run, PayRail is not in test mode")

    from app.main import app

    with SessionLocal() as session:
        has_data = session.scalar(select(Customer.id).limit(1)) is not None
    if has_data and not reset:
        sys.exit("demo seed: database already has customers; pass --reset to wipe and reload")
    if reset:
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)

    internal = {"X-Internal-Token": settings.internal_token}
    with TestClient(app) as api:
        for code, name, interval, amount in PLANS:
            _ok(api.post("/plans", json={"code": code, "name": name, "interval": interval, "unit_amount_cents": amount}), f"plan {code}")

        subs: dict[str, int] = {}
        customers: dict[str, int] = {}
        for c in CUSTOMERS:
            cust = _ok(api.post("/customers", json={"name": c.name, "email": f"billing@{c.domain}.example", "tax_rate": c.tax_rate}), c.name)
            customers[c.name] = cust["id"]
            _ok(api.put(f"/customers/{cust['id']}/payment-method",
                        json={"card_number": GOOD_CARD, "exp_month": 12, "exp_year": 2029, "cvc": "123"}), f"card for {c.name}")
            sub = _ok(api.post("/subscriptions", json={"customer_id": cust["id"], "plan_code": c.plan, "quantity": c.seats,
                                                        "start_on": c.start.isoformat()}), f"subscription for {c.name}")
            subs[c.name] = sub["id"]
            with SessionLocal() as session:
                session.execute(update(Customer).where(Customer.id == cust["id"]).values(created_at=_at(c.start, 9)))
                session.commit()

        events: dict[date, list[tuple[Demo, str, object]]] = {}
        for c in CUSTOMERS:
            for day, action, arg in c.events:
                events.setdefault(day, []).append((c, action, arg))

        day = REPLAY_FROM
        while day <= until:
            for c, action, arg in events.get(day, []):
                cid, sid = customers[c.name], subs[c.name]
                if action == "seats":
                    _ok(api.post(f"/subscriptions/{sid}/change", json={"quantity": arg, "effective_on": day.isoformat()}), f"seats {c.name}")
                elif action == "cancel":
                    _ok(api.post(f"/subscriptions/{sid}/cancel"), f"cancel {c.name}")
                elif action == "card":
                    _ok(api.put(f"/customers/{cid}/payment-method",
                                json={"card_number": arg, "exp_month": 8, "exp_year": 2028, "cvc": "123"}), f"card {c.name}")
                elif action in ("refund", "credit"):
                    with SessionLocal() as session:
                        inv = session.scalar(select(Invoice).where(Invoice.customer_id == cid, Invoice.status == "paid")
                                             .order_by(Invoice.id.desc()).limit(1))
                        pay = session.scalar(select(Payment.id).where(Payment.invoice_id == inv.id, Payment.status == "succeeded"))
                    if action == "refund":
                        _ok(api.post(f"/payments/{pay}/refund", json={"amount_cents": arg}), f"refund {c.name}")
                    else:
                        _ok(api.post(f"/invoices/{inv.id}/credit-notes",
                                     json={"amount_cents": arg, "reason": "service_outage", "memo": "Scheduling outage 9 June",
                                           "created_by": "raj.p"}), f"credit {c.name}")

            before = _max_ids()
            _ok(api.post("/internal/billing-run", json={"run_date": day.isoformat(), "charge": True}, headers=internal), f"billing run {day}")
            _backdate(*before, day)
            day += timedelta(days=1)

    with SessionLocal() as session:
        n_inv = len(session.scalars(select(Invoice.id)).all())
        n_pay = len(session.scalars(select(Payment.id)).all())
    print(f"demo seed: {len(PLANS)} plans, {len(CUSTOMERS)} customers, {n_inv} invoices, {n_pay} payments "
          f"(replayed {REPLAY_FROM} to {until})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reset", action="store_true", help="drop and recreate all billing tables first")
    parser.add_argument("--until", type=date.fromisoformat, default=date.today(), help="last day to replay (default: today)")
    args = parser.parse_args()
    run(args.reset, args.until)
