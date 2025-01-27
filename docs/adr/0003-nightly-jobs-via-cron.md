# 0003. Run scheduled jobs from cron

- **Status:** Accepted
- **Date:** 2025-01-27
- **Deciders:** sam.t, owen.b

## Context

Dunning and the month-end revenue export need to run on a schedule. We don't have a job scheduler.

## Decision

Package each job as its own container and run it from cron on the jobs host (`deploy/crontab`).

## Consequences

- No new infrastructure.
- No retries or alerting beyond log files. A failed run is noticed when someone checks the logs or Finance asks where the file is.
