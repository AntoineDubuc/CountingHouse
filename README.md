# Countinghouse

Larkfield Systems' billing platform: subscriptions, invoicing and payments for our customers and resellers.

| Component | What it does |
|---|---|
| `services/billing-api` | Customers, plans, subscriptions, invoices, payments. Talks to PayRail. |
| `services/customer-portal` | Customers see their plan, view and pay invoices, and update their card. |
| `services/finance-console` | Internal: revenue dashboard, customers, invoices, payments and collections for Finance. Read-only on the billing database. |
| `services/partner-webhooks` | Sends invoice events to resellers. |
| `jobs/dunning-worker` | Nightly: retries failed payments and emails customers. |
| `jobs/revenue-export` | Monthly: revenue files for Finance, uploaded to the accounting system. |
| `stubs/payrail-stub` | Fake PayRail v1 API for local development and tests. |

Payments go through **PayRail** (API v1). See `docs/adr/` for the main design decisions.

## Running locally

```sh
cp .env.example .env
docker compose up --build
```

- billing-api: http://localhost:8000/docs
- customer portal: http://localhost:8001
- partner-webhooks: http://localhost:8002
- finance console: http://localhost:8003

Load a year of demo customers, invoices and payments (wipes the local database):

```sh
docker compose exec billing-api python -m app.demo_seed --reset
```

Sign in to the portal as a demo customer with a link from:

```sh
docker compose exec customer-portal python -c "from portal.auth import make_token; print('http://localhost:8001/login/' + make_token(1))"
```

Some portal and console buttons (plan changes, seat changes, exports, notes) are placeholders and show a "coming soon" notice.

Jobs run on demand:

```sh
docker compose run --rm dunning-worker
docker compose run --rm revenue-export python -m export.run 2026-09
```

## Tests

Each service has its own tests:

```sh
cd services/billing-api && pip install -r requirements.txt && python -m pytest
```

## Backlog

Known work is tracked in `BACKLOG.md`.
