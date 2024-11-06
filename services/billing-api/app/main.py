import logging

from fastapi import FastAPI

from app.db import Base, engine
from app.routes import customers, internal, invoices, payments, plans, subscriptions

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="billing-api", version="3.4.0")


