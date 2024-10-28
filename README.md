# Countinghouse

Larkfield Systems' billing platform: subscriptions, invoicing and payments for our customers and resellers.

| Component | What it does |
|---|---|
| `services/billing-api` | Customers, plans, subscriptions, invoices, payments. Talks to PayRail. |
| `services/customer-portal` | Customers view invoices, pay, and update their card. |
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
