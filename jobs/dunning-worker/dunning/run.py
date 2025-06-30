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

    billing.record_retry(candidate["invoice_id"], status, charge_id, failure, final=final and status != "succeeded")
    if status == "succeeded":
        return "recovered"
    if final:
        notify.send("final_notice", candidate)
        return "uncollectible"
    next_on = schedule.next_retry_date({**candidate, "attempts": candidate["attempts"] + 1}, today)
    if next_on and schedule.should_remind(candidate, failure):
        notify.send("retry_failed", candidate, next_attempt_on=next_on.isoformat())
        billing.record_reminder(candidate["invoice_id"], next_on)
    return "failed"


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    today = date.today()
    payrail = PayRailV1Client()
    results: dict[str, int] = {}
    for candidate in billing.fetch_candidates():
        try:
            outcome = process(candidate, payrail, today)
        except Exception:  # keep going; one bad invoice shouldn't stop the run
            log.exception("failed processing invoice %s", candidate.get("invoice_number"))
            outcome = "error"
        results[outcome] = results.get(outcome, 0) + 1
    log.info("dunning run complete: %s", results)
    return 1 if results.get("error") else 0


if __name__ == "__main__":
    sys.exit(main())
