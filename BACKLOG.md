# Backlog

Open items, oldest first. Owner and estimate are as recorded when the item was opened.

---

## 1. Migrate PayRail v1 → v2

- **Opened:** April 2025 by dana.k · **Labels:** tech-debt, payments · **Owner:** unassigned

PayRail is deprecating v1. We need to move billing-api to the v2 client. Should be straightforward: swap the client library. Est. ~2 weeks.

- *July 2025, raj.p:* PayRail announced the v1 retirement date: March 31, 2027. After that date v1 calls carry a legacy surcharge; full shutdown later in 2027.
- *January 2026, dana.k:* Bumping this. Still on v1.

## 2. Month-end revenue export needs manual fixes

- **Opened:** June 2025 by Finance (via raj.p) · **Labels:** finance, reporting · **Owner:** unassigned

Every month Finance spends about 20 hours fixing the revenue file before it goes into the accounting system: prorated lines, credit notes and annual plans don't line up.

## 3. Automate credit notes

- **Opened:** July 2025 by raj.p · **Labels:** finance · **Owner:** unassigned

Credit notes are entered by hand through the API by Finance. Add rules for common cases (service outages, downgrades).

## 4. Smarter dunning retry timing

- **Opened:** September 2025 by mia.l · **Labels:** payments, revenue · **Owner:** unassigned

Retries happen on fixed days (1, 3, 7, 14). Retrying soft declines around paydays should recover more failed payments.

## 5. Database backups have never been test-restored

- **Opened:** October 2025 by owen.b · **Labels:** ops, risk · **Owner:** owen.b

We take nightly `pg_dump`s (`deploy/backup.sh`) but have never restored one. We don't know if they work or how long a restore takes.

## 6. Refund audit trail for enterprise contract

- **Opened:** November 2025 by dana.k · **Labels:** compliance, contract · **Owner:** unassigned

A large customer's renewal contract requires an audit trail of who issued each refund and why, in place by their renewal date.

## 7. Upgrade PostgreSQL 15 → 17

- **Opened:** December 2025 by owen.b · **Labels:** ops, tech-debt · **Owner:** unassigned

PostgreSQL 15 community support ends November 2027.

## 8. Refactor build_invoice()

- **Opened:** January 2026 by raj.p · **Labels:** tech-debt · **Owner:** unassigned

`services/billing-api/app/invoicing.py:build_invoice` has a branch for every pricing rule since 2022. Hard to change safely, thin tests.

## 9. Retry failed reseller webhook deliveries

- **Opened:** March 2026 by mia.l · **Labels:** partners · **Owner:** unassigned

Deliveries are attempted once. Two resellers have reported missing `invoice.paid` events.

## 10. Portal dark mode

- **Opened:** April 2026 by a customer request · **Labels:** portal, nice-to-have · **Owner:** unassigned

## 11. Redesign the customer portal

- **Opened:** June 2026 by product · **Labels:** portal · **Owner:** unassigned

The portal looks dated. Redesign it.

## 12. SSO for the customer portal

- **Opened:** August 2026 by sales · **Labels:** portal, sales · **Owner:** unassigned

A large prospect needs SSO (SAML) for their finance team to use the portal.
