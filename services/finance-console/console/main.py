"""Finance console: Larkfield's internal view of customers, revenue and collections.

Reads the shared billing database (read-only). Actions that would change
billing data are placeholders (``data-mock`` in the templates) until they are
built on billing-api.
"""
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from console import activity, auth, config, formatting, metrics, mock
from console.repo import Repo, get_repo

HERE = Path(__file__).parent

app = FastAPI(title="finance-console", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(HERE / "static")), name="static")
templates = Jinja2Templates(directory=str(HERE / "templates"))
formatting.register(templates.env)


PAGE_SIZE = 50


def today() -> date:
    return date.today()


def current_staff(request: Request) -> dict:
    staff = auth.read_session(request.cookies.get(auth.COOKIE_NAME, ""))
    if staff is None:
        raise HTTPException(401, "sign in")
    return staff


@app.exception_handler(401)
def unauthorized(request: Request, exc: HTTPException):
    return RedirectResponse("/signin", status_code=303)


@app.exception_handler(404)
def not_found(request: Request, exc: HTTPException):
    return templates.TemplateResponse(request, "not_found.html", {}, status_code=404)


def page(request: Request, name: str, active: str, staff: dict, **context):
    return templates.TemplateResponse(
        request, name, {"active": active, "staff": staff, "today": today(), "page_size": PAGE_SIZE, **context}
    )


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/signin", response_class=HTMLResponse)
def signin_page(request: Request):
    return templates.TemplateResponse(request, "signin.html", {})


@app.post("/signin")
def signin():
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(auth.COOKIE_NAME, auth.make_session(auth.DEMO_STAFF), httponly=True, secure=True, samesite="lax")
    return response


@app.get("/signout")
def signout():
    response = RedirectResponse("/signin", status_code=303)
    response.delete_cookie(auth.COOKIE_NAME)
    return response


# ---------- shared roll-ups ----------

def _overdue(inv: dict, on: date) -> bool:
    due = metrics.as_date(inv.get("due_at"))
    return inv["status"] == "open" and due is not None and due < on


def account_rows(repo: Repo, on: date) -> list[dict]:
    subs_by_customer: dict[int, list[dict]] = defaultdict(list)
    for s in repo.subscriptions():
        subs_by_customer[s["customer_id"]].append(s)
    open_by_customer: dict[int, list[dict]] = defaultdict(list)
    for inv in repo.invoices():
        if inv["status"] == "open":
            open_by_customer[inv["customer_id"]].append(inv)
    rows = []
    for c in repo.customers():
        sub = metrics.latest_subscription(subs_by_customer[c["id"]])
        open_invoices = open_by_customer[c["id"]]
        overdue = any(_overdue(i, on) for i in open_invoices)
        rows.append(
            {
                **c,
                "sub": sub,
                "mrr": metrics.monthly_value_cents(sub) if sub and metrics.is_live(sub) else 0,
                "balance": sum(i["total_cents"] for i in open_invoices),
                "status": metrics.account_status(sub, overdue),
            }
        )
    return rows


# ---------- pages ----------

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, staff: dict = Depends(current_staff), repo: Repo = Depends(get_repo)):
    on = today()
    subs = repo.subscriptions()
    invoices = repo.invoices()
    payments = repo.payments()
    live = [s for s in subs if metrics.is_live(s)]
    open_invoices = [i for i in invoices if i["status"] == "open"]

    def collected_between(start: date, end: date) -> int:
        return sum(
            p["amount_cents"] - (p["refunded_cents"] or 0)
            for p in payments
            if p["status"] in ("succeeded", "refunded") and start <= metrics.as_date(p["attempted_at"]) < end
        )

    last30 = collected_between(on - timedelta(days=29), on + timedelta(days=1))
    prev30 = collected_between(on - timedelta(days=59), on - timedelta(days=29))
    series = metrics.monthly_series(invoices, payments, on)
    return page(
        request,
        "dashboard.html",
        "dashboard",
        staff,
        mrr=metrics.mrr_cents(subs),
        live_count=len(live),
        seats=sum(s["quantity"] for s in live),
        canceling=sum(1 for s in live if s["cancel_at_period_end"]),
        last30=last30,
        last30_change=metrics.change_pct(last30, prev30),
        outstanding=sum(i["total_cents"] for i in open_invoices),
        open_count=len(open_invoices),
        overdue_count=sum(1 for i in open_invoices if _overdue(i, on)),
        series=series,
        series_max=max([max(r["billed"], r["collected"]) for r in series] + [1]),
        mix=metrics.plan_mix(subs),
        renewals=metrics.upcoming_renewals(subs, on, 30),
        recent=payments[:7],
        collections=repo.collections(),
    )


@app.get("/customers", response_class=HTMLResponse)
def customers(request: Request, staff: dict = Depends(current_staff), repo: Repo = Depends(get_repo)):
    rows = account_rows(repo, today())
    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        counts[r["status"][0]] += 1
    return page(request, "customers.html", "customers", staff, rows=rows, counts=counts)


@app.get("/customers/{customer_id}", response_class=HTMLResponse)
def customer_detail(customer_id: int, request: Request, staff: dict = Depends(current_staff), repo: Repo = Depends(get_repo)):
    customer = repo.customer(customer_id)
    if customer is None:
        raise HTTPException(404, "customer not found")
    on = today()
    subs = repo.subscriptions(customer_id)
    sub = metrics.latest_subscription(subs)
    invoices = repo.invoices(customer_id)
    payments = repo.payments(customer_id)
    credit_notes = repo.credit_notes(customer_id)
    open_invoices = [i for i in invoices if i["status"] == "open"]
    overdue = any(_overdue(i, on) for i in open_invoices)
    return page(
        request,
        "customer.html",
        "customers",
        staff,
        customer=customer,
        sub=sub,
        status=metrics.account_status(sub, overdue),
        mrr=metrics.monthly_value_cents(sub) if sub and metrics.is_live(sub) else 0,
        invoices=invoices,
        payments=payments,
        card=repo.payment_method(customer_id),
        credit_notes=credit_notes,
        balance=sum(i["total_cents"] for i in open_invoices),
        lifetime=sum(p["amount_cents"] - (p["refunded_cents"] or 0) for p in payments if p["status"] in ("succeeded", "refunded")),
        timeline=activity.timeline(customer, sub, invoices, payments, credit_notes)[:8],
        notes=mock.account_notes(customer),
    )


@app.get("/invoices", response_class=HTMLResponse)
def invoices(request: Request, staff: dict = Depends(current_staff), repo: Repo = Depends(get_repo)):
    on = today()
    rows = repo.invoices()
    for r in rows:
        r["overdue"] = _overdue(r, on)
    open_rows = [r for r in rows if r["status"] == "open"]
    this_month = on.replace(day=1)
    return page(
        request,
        "invoices.html",
        "invoices",
        staff,
        rows=rows,
        open_total=sum(r["total_cents"] for r in open_rows),
        overdue_total=sum(r["total_cents"] for r in open_rows if r["overdue"]),
        issued_this_month=sum(r["total_cents"] for r in rows if (metrics.as_date(r["issued_at"]) or on) >= this_month),
        counts={"all": len(rows), "open": len(open_rows), "paid": sum(1 for r in rows if r["status"] == "paid")},
    )


@app.get("/invoices/{invoice_id}", response_class=HTMLResponse)
def invoice_detail(invoice_id: int, request: Request, staff: dict = Depends(current_staff), repo: Repo = Depends(get_repo)):
    invoice = repo.invoice(invoice_id)
    if invoice is None:
        raise HTTPException(404, "invoice not found")
    invoice["overdue"] = _overdue(invoice, today())
    return page(
        request,
        "invoice.html",
        "invoices",
        staff,
        invoice=invoice,
        lines=repo.invoice_lines(invoice_id),
        payments=[p for p in repo.payments(invoice["customer_id"]) if p["invoice_id"] == invoice_id],
        credit_notes=[c for c in repo.credit_notes(invoice["customer_id"]) if c["invoice_id"] == invoice_id],
    )


@app.get("/payments", response_class=HTMLResponse)
def payments(request: Request, staff: dict = Depends(current_staff), repo: Repo = Depends(get_repo)):
    rows = repo.payments()
    succeeded = [r for r in rows if r["status"] in ("succeeded", "refunded")]
    return page(
        request,
        "payments.html",
        "payments",
        staff,
        rows=rows,
        gross=sum(r["amount_cents"] for r in succeeded),
        refunded=sum(r["refunded_cents"] or 0 for r in rows),
        failed=sum(1 for r in rows if r["status"] == "failed"),
        success_rate=(len(succeeded) / len(rows)) if rows else None,
    )


@app.get("/collections", response_class=HTMLResponse)
def collections(request: Request, staff: dict = Depends(current_staff), repo: Repo = Depends(get_repo)):
    on = today()
    rows = repo.collections()
    failures: dict[int, str] = {}
    for p in repo.payments():
        if p["status"] == "failed" and p["invoice_id"] not in failures:
            failures[p["invoice_id"]] = p["failure_code"] or "processor_error"
    for r in rows:
        r["failure_code"] = failures.get(r["invoice_id"], "—")
        due = metrics.as_date(r["due_at"])
        r["days_overdue"] = max((on - due).days, 0) if due else 0
    return page(
        request,
        "collections.html",
        "collections",
        staff,
        rows=rows,
        at_risk=sum(r["total_cents"] for r in rows),
        accounts=len({r["customer_id"] for r in rows}),
        oldest=max((r["days_overdue"] for r in rows), default=0),
    )


@app.get("/reports", response_class=HTMLResponse)
def reports(request: Request, staff: dict = Depends(current_staff)):
    return page(request, "reports.html", "reports", staff, exports=mock.revenue_exports(today()))


@app.get("/settings", response_class=HTMLResponse)
def settings(request: Request, staff: dict = Depends(current_staff)):
    return page(request, "settings.html", "settings", staff, team=mock.FINANCE_TEAM, portal_url=config.PORTAL_URL)
