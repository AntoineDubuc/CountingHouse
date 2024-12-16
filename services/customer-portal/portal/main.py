from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from portal import auth, config
from portal.billing_client import BillingClient, BillingError, get_billing

app = FastAPI(title="customer-portal", version="2.2.0")
templates = Jinja2Templates(directory=str(Path(__file__).with_name("templates")))
templates.env.filters["money"] = lambda cents, cur="usd": f"{(cents or 0) / 100:,.2f} {cur.upper()}"


