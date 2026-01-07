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


