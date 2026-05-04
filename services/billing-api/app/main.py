import logging

from fastapi import FastAPI

from app.db import Base, engine
from app.routes import customers, internal, invoices, payments, plans, subscriptions

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="billing-api", version="3.4.0")


@app.on_event("startup")
def create_tables() -> None:
    Base.metadata.create_all(engine)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


app.include_router(customers.router)
app.include_router(plans.router)
app.include_router(subscriptions.router)
app.include_router(invoices.router)
app.include_router(payments.router)
app.include_router(internal.router)
