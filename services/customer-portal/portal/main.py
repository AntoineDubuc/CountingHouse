from datetime import date
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from portal import auth, config, formatting, mock
from portal.billing_client import BillingClient, BillingError, get_billing

HERE = Path(__file__).parent

app = FastAPI(title="customer-portal", version="3.0.0")
app.mount("/static", StaticFiles(directory=str(HERE / "static")), name="static")
templates = Jinja2Templates(directory=str(HERE / "templates"))
formatting.register(templates.env)
templates.env.globals["support_email"] = config.SUPPORT_EMAIL


def current_customer(request: Request) -> int:
    token = request.cookies.get(auth.COOKIE_NAME, "")
    customer_id = auth.read_token(token) if token else None
    if customer_id is None:
        raise HTTPException(401, "sign in using the link in your invoice email")
    return customer_id


@app.exception_handler(401)
def unauthorized(request: Request, exc: HTTPException):
    return templates.TemplateResponse(request, "login.html", {}, status_code=401)


@app.exception_handler(404)
def not_found(request: Request, exc: HTTPException):
    return templates.TemplateResponse(request, "not_found.html", {}, status_code=404)


def current_subscription(subs: list[dict]) -> Optional[dict]:
    """The subscription a customer thinks of as "my plan": the live one, else the latest."""
    live = [s for s in subs if s["status"] != "canceled"]
    return (live or subs or [None])[0]


def renewal_estimate(sub: Optional[dict]) -> Optional[int]:
    if not sub or sub["status"] == "canceled" or sub["cancel_at_period_end"]:
        return None
    return sub["plan"]["unit_amount_cents"] * sub["quantity"]


def page(request: Request, name: str, active: str, customer: dict, **context):
    return templates.TemplateResponse(request, name, {"active": active, "customer": customer, **context})


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/login/{token}")
def login(token: str):
    if auth.read_token(token) is None:
        raise HTTPException(401, "link expired")
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(auth.COOKIE_NAME, token, httponly=True, secure=True, samesite="lax")
    return response


@app.get("/logout")
def logout():
    response = RedirectResponse("/signed-out", status_code=303)
    response.delete_cookie(auth.COOKIE_NAME)
    return response


@app.get("/signed-out", response_class=HTMLResponse)
def signed_out(request: Request):
    return templates.TemplateResponse(request, "login.html", {"signed_out": True})


@app.get("/", response_class=HTMLResponse)
def overview(request: Request, customer_id: int = Depends(current_customer), billing: BillingClient = Depends(get_billing)):
    customer = billing.customer(customer_id)
    invoices = billing.invoices(customer_id)
    sub = current_subscription(billing.subscriptions(customer_id))
    open_invoices = [i for i in invoices if i["status"] == "open"]
    return page(
        request,
        "overview.html",
        "overview",
        customer,
        sub=sub,
        renewal=renewal_estimate(sub),
        card=billing.payment_method(customer_id),
        recent=invoices[:5],
        open_invoices=open_invoices,
        open_total=sum(i["total_cents"] for i in open_invoices),
        paid_this_year=sum(i["total_cents"] for i in invoices if i["status"] == "paid" and str(i["period_start"]).startswith(str(date.today().year))),
    )


@app.get("/plan", response_class=HTMLResponse)
def plan(request: Request, customer_id: int = Depends(current_customer), billing: BillingClient = Depends(get_billing)):
    customer = billing.customer(customer_id)
    sub = current_subscription(billing.subscriptions(customer_id))
    plans = billing.plans()
    interval = sub["plan"]["interval"] if sub else "month"
    catalog = [
        {**p, "features": mock.plan_features(p["code"]), "current": bool(sub and p["id"] == sub["plan_id"])}
        for p in plans
        if p["interval"] == interval
    ]
    return page(
        request,
        "plan.html",
        "plan",
        customer,
        sub=sub,
        renewal=renewal_estimate(sub),
        catalog=catalog,
        card=billing.payment_method(customer_id),
    )


@app.get("/invoices", response_class=HTMLResponse)
def invoices(request: Request, customer_id: int = Depends(current_customer), billing: BillingClient = Depends(get_billing)):
    customer = billing.customer(customer_id)
    rows = billing.invoices(customer_id)
    open_total = sum(i["total_cents"] for i in rows if i["status"] == "open")
    return page(request, "invoices.html", "invoices", customer, invoices=rows, open_total=open_total)


def _invoice_page(request: Request, billing: BillingClient, customer_id: int, invoice: dict, error: Optional[str], status_code: int = 200):
    return templates.TemplateResponse(
        request,
        "invoice.html",
        {
            "active": "invoices",
            "customer": billing.customer(customer_id),
            "invoice": invoice,
            "card": billing.payment_method(customer_id),
            "error": error,
        },
        status_code=status_code,
    )


@app.get("/invoices/{invoice_id}", response_class=HTMLResponse)
def invoice_detail(
    request: Request,
    invoice_id: int,
    customer_id: int = Depends(current_customer),
    billing: BillingClient = Depends(get_billing),
):
    invoice = billing.invoice(invoice_id)
    if invoice["customer_id"] != customer_id:
        raise HTTPException(404, "invoice not found")
    return _invoice_page(request, billing, customer_id, invoice, None)


@app.post("/invoices/{invoice_id}/pay", response_class=HTMLResponse)
def pay(
    request: Request,
    invoice_id: int,
    customer_id: int = Depends(current_customer),
    billing: BillingClient = Depends(get_billing),
):
    invoice = billing.invoice(invoice_id)
    if invoice["customer_id"] != customer_id:
        raise HTTPException(404, "invoice not found")
    error = None
    try:
        payment = billing.pay(invoice_id)
        if payment["status"] != "succeeded":
            error = "Your card was declined. Please update your card and try again."
    except BillingError as exc:
        error = "We couldn't take this payment right now." if exc.status >= 500 else exc.detail
    if error:
        return _invoice_page(request, billing, customer_id, invoice, error, status_code=402)
    return RedirectResponse(f"/invoices/{invoice_id}?paid=1", status_code=303)


@app.get("/payment-method", response_class=HTMLResponse)
def payment_method(request: Request, customer_id: int = Depends(current_customer), billing: BillingClient = Depends(get_billing)):
    return page(
        request,
        "payment_method.html",
        "payment",
        billing.customer(customer_id),
        card=billing.payment_method(customer_id),
        error=None,
        saved=request.query_params.get("saved") == "1",
    )


@app.post("/payment-method", response_class=HTMLResponse)
def update_payment_method(
    request: Request,
    card_number: str = Form(...),
    exp_month: int = Form(...),
    exp_year: int = Form(...),
    cvc: str = Form(...),
    customer_id: int = Depends(current_customer),
    billing: BillingClient = Depends(get_billing),
):
    card = {"card_number": card_number.replace(" ", ""), "exp_month": exp_month, "exp_year": exp_year, "cvc": cvc}
    try:
        billing.update_card(customer_id, card)
    except BillingError as exc:
        return templates.TemplateResponse(
            request,
            "payment_method.html",
            {
                "active": "payment",
                "customer": billing.customer(customer_id),
                "card": billing.payment_method(customer_id),
                "error": exc.detail,
                "saved": False,
            },
            status_code=402,
        )
    return RedirectResponse("/payment-method?saved=1", status_code=303)


@app.get("/team", response_class=HTMLResponse)
def team(request: Request, customer_id: int = Depends(current_customer), billing: BillingClient = Depends(get_billing)):
    customer = billing.customer(customer_id)
    sub = current_subscription(billing.subscriptions(customer_id))
    seats = sub["quantity"] if sub else 1
    return page(request, "team.html", "team", customer, sub=sub, seats=seats, members=mock.team_members(customer, seats))


@app.get("/settings", response_class=HTMLResponse)
def settings(request: Request, customer_id: int = Depends(current_customer), billing: BillingClient = Depends(get_billing)):
    return page(request, "settings.html", "settings", billing.customer(customer_id))
