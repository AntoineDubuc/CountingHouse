from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: str
    reseller_id: Optional[int] = None
    tax_rate: float = 0.0
    currency: str = "usd"


class CustomerOut(ORM):
    id: int
    name: str
    email: str
    reseller_id: Optional[int]
    credit_balance_cents: int
    currency: str


class CardIn(BaseModel):
    card_number: str
    exp_month: int
    exp_year: int
    cvc: str


class PaymentMethodOut(ORM):
    id: int
    brand: str
    last4: str
    exp_month: int
    exp_year: int


class PlanIn(BaseModel):
    code: str
    name: str
    interval: str = Field(pattern="^(month|year)$")
    unit_amount_cents: int = Field(ge=0)
    currency: str = "usd"
    minimum_charge_cents: int = 0
    trial_days: int = 0


class PlanOut(ORM):
    id: int
    code: str
    name: str
    interval: str
    unit_amount_cents: int
    currency: str


class SubscriptionIn(BaseModel):
    customer_id: int
    plan_code: str
    quantity: int = Field(default=1, ge=1)
    coupon_code: Optional[str] = None
    start_on: Optional[date] = None


class SubscriptionOut(ORM):
    id: int
    customer_id: int
    plan_id: int
    status: str
    quantity: int
    current_period_start: date
    current_period_end: date
    trial_end: Optional[date]
    cancel_at_period_end: bool


class CustomerSubscriptionOut(SubscriptionOut):
    plan: PlanOut


class ChangePlanIn(BaseModel):
    plan_code: Optional[str] = None
    quantity: Optional[int] = Field(default=None, ge=1)
    effective_on: Optional[date] = None


class InvoiceLineOut(ORM):
    description: str
    quantity: int
    unit_amount_cents: int
    amount_cents: int
    proration: bool


class InvoiceOut(ORM):
    id: int
    number: str
    customer_id: int
    status: str
    currency: str
    subtotal_cents: int
    discount_cents: int
    credit_applied_cents: int
    tax_cents: int
    total_cents: int
    period_start: date
    period_end: date
    due_at: Optional[datetime]
    paid_at: Optional[datetime]
    lines: list[InvoiceLineOut] = []


class PaymentOut(ORM):
    id: int
    invoice_id: int
    amount_cents: int
    status: str
    attempt_number: int
    payrail_v1_charge_id: Optional[str]
    failure_code: Optional[str]
    refunded_cents: int


class RefundIn(BaseModel):
    amount_cents: Optional[int] = Field(default=None, gt=0)
    reason: str = "requested_by_customer"


class CreditNoteIn(BaseModel):
    amount_cents: int = Field(gt=0)
    reason: str
    memo: Optional[str] = None
    created_by: str


class CreditNoteOut(ORM):
    id: int
    invoice_id: int
    amount_cents: int
    reason: str
    created_at: datetime


class RetryResultIn(BaseModel):
    payrail_v1_charge_id: Optional[str] = None
    status: str = Field(pattern="^(succeeded|failed)$")
    failure_code: Optional[str] = None
    final_attempt: bool = False


class BillingRunIn(BaseModel):
    run_date: date
    charge: bool = True
