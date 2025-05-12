# 0004. Separate service for reseller webhooks

- **Status:** Accepted
- **Date:** 2025-05-12
- **Deciders:** mia.l, dana.k

## Context

Resellers want to know when their customers' invoices are finalized, paid or fail. Sending from billing-api directly would slow down payment requests.

## Decision

billing-api posts internal events to a separate partner-webhooks service, which builds versioned, signed payloads and delivers them.

## Consequences

- Payload format is a contract with resellers (version `2023-02`). Breaking changes need at least 30 days' notice.
- The payload includes PayRail charge details because resellers asked for them for reconciliation.
- Deliveries are attempted once; failed deliveries are recorded but not retried.
