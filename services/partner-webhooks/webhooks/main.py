from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from webhooks import config
from webhooks.db import Base, engine, get_session
from webhooks.models import Delivery, ResellerEndpoint
from webhooks.payloads import build_payload
from webhooks.sender import deliver

app = FastAPI(title="partner-webhooks", version="1.6.0")


@app.on_event("startup")
def create_tables() -> None:
    Base.metadata.create_all(engine, tables=[Delivery.__table__])


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/internal/events", status_code=202)
def receive_event(event: dict, x_internal_token: str = Header(default=""), session: Session = Depends(get_session)):
    if x_internal_token != config.INTERNAL_TOKEN:
        raise HTTPException(401, "internal endpoint")
    reseller = session.get(ResellerEndpoint, event.get("reseller_id"))
    if reseller is None:
        raise HTTPException(404, "unknown reseller")
    try:
        payload = build_payload(event)
    except (KeyError, ValueError) as exc:
        raise HTTPException(422, f"bad event: {exc}")
    delivery = deliver(session, reseller, event["type"], payload)
    session.commit()
    return {"delivery_id": delivery.id, "status": delivery.status}


@app.get("/deliveries")
def list_deliveries(reseller_id: int, status: str | None = None, session: Session = Depends(get_session)):
    query = select(Delivery).where(Delivery.reseller_id == reseller_id)
    if status:
        query = query.where(Delivery.status == status)
    rows = session.scalars(query.order_by(Delivery.created_at.desc()).limit(200)).all()
    return [
        {"id": d.id, "event_type": d.event_type, "status": d.status, "response_code": d.response_code}
        for d in rows
    ]
