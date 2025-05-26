import logging
import smtplib
from email.message import EmailMessage

from dunning import config

log = logging.getLogger(__name__)

TEMPLATES = {
    "retry_failed": (
        "Payment failed for invoice {invoice_number}",
        "Hi {customer_name},\n\nWe couldn't collect {amount} for invoice {invoice_number}. "
        "We'll try again on {next_attempt_on}. To update your card: {portal_url}/payment-method\n\nThanks,\nBilling",
    ),
    "final_notice": (
        "Final notice: invoice {invoice_number}",
        "Hi {customer_name},\n\nWe've been unable to collect {amount} for invoice {invoice_number} "
        "after several attempts. Your account will be suspended unless the invoice is paid: "
        "{portal_url}/invoices\n\nBilling",
    ),
}


def format_amount(cents: int, currency: str) -> str:
    return f"{cents / 100:,.2f} {currency.upper()}"


def send(template: str, candidate: dict, **extra) -> None:
    subject, body = TEMPLATES[template]
    values = {
        "invoice_number": candidate["invoice_number"],
        "customer_name": candidate["customer_name"],
        "amount": format_amount(candidate["amount_cents"], candidate["currency"]),
        "portal_url": config.PORTAL_URL,
        **extra,
    }
    msg = EmailMessage()
    msg["From"] = config.MAIL_FROM
    msg["To"] = candidate["customer_email"]
    msg["Subject"] = subject.format(**values)
    msg.set_content(body.format(**values))
    if not config.SMTP_HOST or config.DRY_RUN:
        log.info("[email] to=%s subject=%s", msg["To"], msg["Subject"])
        return
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as smtp:
        smtp.starttls()
        if config.SMTP_USER:
            smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
        smtp.send_message(msg)
