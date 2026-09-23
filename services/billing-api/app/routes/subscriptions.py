from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.invoicing import add_interval
from app.models import Coupon, Customer, Plan, Subscription
from app.schemas import ChangePlanIn, SubscriptionIn, SubscriptionOut

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


def _plan_by_code(session: Session, code: str) -> Plan:
    plan = session.scalar(select(Plan).where(Plan.code == code, Plan.active.is_(True)))
    if plan is None:
        raise HTTPException(404, f"plan {code} not found")
    return plan


def _get_subscription(session: Session, subscription_id: int) -> Subscription:
    sub = session.get(Subscription, subscription_id)
    if sub is None:
        raise HTTPException(404, "subscription not found")
    return sub


@router.post("", response_model=SubscriptionOut, status_code=201)
def create_subscription(body: SubscriptionIn, session: Session = Depends(get_session)):
    if session.get(Customer, body.customer_id) is None:
        raise HTTPException(404, "customer not found")
    plan = _plan_by_code(session, body.plan_code)
    coupon = None
    if body.coupon_code:
        coupon = session.scalar(select(Coupon).where(Coupon.code == body.coupon_code))
        if coupon is None:
            raise HTTPException(404, "coupon not found")
    start = body.start_on or date.today()
    sub = Subscription(
        customer_id=body.customer_id,
        plan_id=plan.id,
        coupon_id=coupon.id if coupon else None,
        quantity=body.quantity,
        current_period_start=start,
        current_period_end=add_interval(start, plan.interval),
        trial_end=start + timedelta(days=plan.trial_days) if plan.trial_days else None,
        status="trialing" if plan.trial_days else "active",
    )
    session.add(sub)
    session.commit()
    return sub


@router.get("/{subscription_id}", response_model=SubscriptionOut)
def get_subscription(subscription_id: int, session: Session = Depends(get_session)):
    return _get_subscription(session, subscription_id)


@router.post("/{subscription_id}/change", response_model=SubscriptionOut)
def change_subscription(subscription_id: int, body: ChangePlanIn, session: Session = Depends(get_session)):
    sub = _get_subscription(session, subscription_id)
    if sub.status not in ("active", "trialing"):
        raise HTTPException(409, f"cannot change a {sub.status} subscription")
    effective = body.effective_on or date.today()
    if not (sub.current_period_start <= effective < sub.current_period_end):
        raise HTTPException(422, "effective date must fall in the current period")
    if body.plan_code:
        new_plan = _plan_by_code(session, body.plan_code)
        if new_plan.id == sub.plan_id:
            raise HTTPException(409, "already on that plan")
        if new_plan.currency != sub.plan.currency:
            raise HTTPException(422, "cannot change currency mid-subscription")
        sub.pending_plan_id = new_plan.id
    if body.quantity is not None and body.quantity != sub.quantity:
        sub.previous_quantity = sub.quantity
        sub.quantity = body.quantity
    sub.plan_changed_on = effective
    session.commit()
    return sub


@router.post("/{subscription_id}/cancel", response_model=SubscriptionOut)
def cancel_subscription(subscription_id: int, immediately: bool = False, session: Session = Depends(get_session)):
    sub = _get_subscription(session, subscription_id)
    if immediately:
        sub.status = "canceled"
    else:
        sub.cancel_at_period_end = True
    session.commit()
    return sub
