"""Nightly dunning run. Scheduled by deploy/crontab at 02:30 UTC.

For each open invoice with a failed payment, retry the charge directly with
PayRail on the retry schedule, tell billing-api the result, and email the
customer.
"""
import logging
import sys
from datetime import date

from dunning import billing, config, notify, schedule
from dunning.payrail_v1 import PayRailError, PayRailV1Client

log = logging.getLogger("dunning")


def process(candidate: dict, payrail: PayRailV1Client, today: date) -> str:
    if not schedule.is_due(candidate, today):
        return "skipped"
    if not candidate.get("payrail_v1_token"):
        notify.send("final_notice", candidate)
        billing.record_retry(candidate["invoice_id"], "failed", None, "no_payment_method", final=True)
        return "no_payment_method"

    final = schedule.is_final_attempt(candidate)
    if config.DRY_RUN:
        log.info("dry run: would retry invoice %s", candidate["invoice_number"])
        return "dry_run"
    try:
        charge = payrail.create_charge(
            token=candidate["payrail_v1_token"],
            amount_cents=candidate["amount_cents"],
            currency=candidate["currency"],
            idempotency_key=f"dunning-{candidate['invoice_id']}-{candidate['attempts'] + 1}",
            description=f"Retry for invoice {candidate['invoice_number']}",
        )
        status, charge_id, failure = charge.status, charge.id, charge.failure_code
    except PayRailError as exc:
        status, charge_id, failure = "failed", None, exc.code or "processor_error"
