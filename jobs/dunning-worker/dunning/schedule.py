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


