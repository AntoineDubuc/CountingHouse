from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from portal import auth, config
from portal.billing_client import BillingClient, BillingError, get_billing

app = FastAPI(title="customer-portal", version="2.2.0")
templates = Jinja2Templates(directory=str(Path(__file__).with_name("templates")))
templates.env.filters["money"] = lambda cents, cur="usd": f"{(cents or 0) / 100:,.2f} {cur.upper()}"


def current_customer(request: Request) -> int:
    token = request.cookies.get(auth.COOKIE_NAME, "")
    customer_id = auth.read_token(token) if token else None
    if customer_id is None:
        raise HTTPException(401, "sign in using the link in your invoice email")
    return customer_id


@app.exception_handler(401)
def unauthorized(request: Request, exc: HTTPException):
    return templates.TemplateResponse(request, "login.html", {"support_email": config.SUPPORT_EMAIL}, status_code=401)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/login/{token}")
def login(token: str):
    if auth.read_token(token) is None:
        raise HTTPException(401, "link expired")
    response = RedirectResponse("/invoices", status_code=303)
    response.set_cookie(auth.COOKIE_NAME, token, httponly=True, secure=True, samesite="lax")
    return response


