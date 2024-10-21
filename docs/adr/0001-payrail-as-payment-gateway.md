# 0001. Use PayRail as the payment gateway

- **Status:** Accepted
- **Date:** 2024-10-21 (recorded when this repo was created; the decision dates from 2022)
- **Deciders:** dana.k, owen.b

## Context

We need card and ACH payments for monthly and annual subscriptions, with tokenized cards so we never store card numbers.

## Decision

Use PayRail's v1 API. All charges, refunds and card tokens go through PayRail. We pin `PayRail-Version: 2019-06-01`.

## Consequences

- Card tokens (`tok_v1_…`) and charge ids (`ch_v1_…`) are stored in our database.
- Changing gateways or API versions means re-tokenizing cards and touching everything that stores or reads PayRail ids.
