"""Key/value app settings (currently: monthly technology budget)."""

from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from app.models import AppSetting

MONTHLY_BUDGET_KEY = "monthly_budget"


def get_monthly_budget(db: Session) -> Decimal | None:
    row = db.get(AppSetting, MONTHLY_BUDGET_KEY)
    if row is None:
        return None
    try:
        return Decimal(row.value)
    except InvalidOperation:
        return None


def set_monthly_budget(db: Session, amount: Decimal | None) -> Decimal | None:
    row = db.get(AppSetting, MONTHLY_BUDGET_KEY)
    if amount is None:
        if row is not None:
            db.delete(row)
    elif row is None:
        db.add(AppSetting(key=MONTHLY_BUDGET_KEY, value=str(amount)))
    else:
        row.value = str(amount)
    db.commit()
    return amount
