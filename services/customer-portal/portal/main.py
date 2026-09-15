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


@app.get("/invoices", response_class=HTMLResponse)
def invoices(request: Request, customer_id: int = Depends(current_customer), billing: BillingClient = Depends(get_billing)):
    customer = billing.customer(customer_id)
    rows = billing.invoices(customer_id)
    open_total = sum(i["total_cents"] for i in rows if i["status"] == "open")
    return templates.TemplateResponse(
        request, "invoices.html", {"customer": customer, "invoices": rows, "open_total": open_total}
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
    return templates.TemplateResponse(
        request, "invoice.html", {"invoice": invoice, "card": billing.payment_method(customer_id), "error": None}
    )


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
        return templates.TemplateResponse(
            request,
            "invoice.html",
            {"invoice": invoice, "card": billing.payment_method(customer_id), "error": error},
            status_code=402,
        )
    return RedirectResponse(f"/invoices/{invoice_id}", status_code=303)


@app.get("/payment-method", response_class=HTMLResponse)
def payment_method(request: Request, customer_id: int = Depends(current_customer), billing: BillingClient = Depends(get_billing)):
    return templates.TemplateResponse(
        request, "payment_method.html", {"card": billing.payment_method(customer_id), "error": None}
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
            request, "payment_method.html", {"card": billing.payment_method(customer_id), "error": exc.detail}, status_code=402
        )
    return RedirectResponse("/payment-method", status_code=303)
