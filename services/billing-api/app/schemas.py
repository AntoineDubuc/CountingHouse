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


