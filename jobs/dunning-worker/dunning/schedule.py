"""Retry schedule for failed payments.

Day offsets are counted from the first failure. After the last retry the
invoice is marked uncollectible and handed to Finance.
"""
from datetime import date, datetime, timedelta
from typing import Optional

RETRY_OFFSETS_DAYS = [1, 3, 7, 14]
# Soft declines are worth retrying sooner; hard declines need the customer.
SOFT_DECLINES = {"insufficient_funds", "processor_error", "do_not_honor"}
HARD_DECLINES = {"card_declined", "expired_card", "invalid_source"}


def first_failure_date(candidate: dict) -> date:
    if candidate.get("due_at"):
        return datetime.fromisoformat(candidate["due_at"]).date()
    return date.today()


def next_retry_date(candidate: dict, today: date) -> Optional[date]:
    attempts = candidate["attempts"]
    if attempts > len(RETRY_OFFSETS_DAYS):
        return None
    start = first_failure_date(candidate)
    return start + timedelta(days=RETRY_OFFSETS_DAYS[attempts - 1])


def is_due(candidate: dict, today: date) -> bool:
    if candidate.get("next_attempt_on"):
        return date.fromisoformat(candidate["next_attempt_on"]) <= today
    retry_on = next_retry_date(candidate, today)
    return retry_on is not None and retry_on <= today


def is_final_attempt(candidate: dict) -> bool:
    return candidate["attempts"] >= len(RETRY_OFFSETS_DAYS)


def should_remind(candidate: dict, failure_code: Optional[str]) -> bool:
    if failure_code in HARD_DECLINES:
        return True
    return candidate["reminders_sent"] < 2
