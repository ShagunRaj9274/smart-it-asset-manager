"""Shared fetch-or-404 helpers."""

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models import Asset, Employee, Subscription


def get_employee_or_404(db: Session, employee_pk: int) -> Employee:
    employee = db.get(Employee, employee_pk)
    if employee is None:
        raise NotFoundError(f"Employee with id {employee_pk} was not found.")
    return employee


def get_asset_or_404(db: Session, asset_pk: int, *, for_update: bool = False) -> Asset:
    if for_update:
        # Row lock so two concurrent assign requests cannot both succeed.
        asset = db.get(Asset, asset_pk, with_for_update={"of": Asset})
    else:
        asset = db.get(Asset, asset_pk)
    if asset is None:
        raise NotFoundError(f"Asset with id {asset_pk} was not found.")
    return asset


def get_subscription_or_404(db: Session, subscription_pk: int, *, for_update: bool = False) -> Subscription:
    subscription = db.get(Subscription, subscription_pk, with_for_update=for_update or None)
    if subscription is None:
        raise NotFoundError(f"Subscription with id {subscription_pk} was not found.")
    return subscription
