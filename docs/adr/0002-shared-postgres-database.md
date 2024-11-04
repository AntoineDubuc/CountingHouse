# 0002. One shared PostgreSQL database

- **Status:** Accepted
- **Date:** 2024-11-04
- **Deciders:** dana.k, owen.b

## Context

We have a small team and a handful of services. Running a database per service costs more than it saves at our size.

## Decision

All services use one PostgreSQL database. billing-api owns the billing tables. Other components may read them but should not write to them.

## Consequences

- Simple to run and back up.
- Readers of billing tables (for example, reporting jobs) are coupled to billing-api's schema. Schema changes must be checked against them.
