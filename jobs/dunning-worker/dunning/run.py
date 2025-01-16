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


