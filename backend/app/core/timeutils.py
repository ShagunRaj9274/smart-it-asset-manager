"""Date helpers. Every 'today' in the system is computed in IST (configurable)."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

from app.core.config import get_settings
from app.core.enums import BillingCycle

# Months advanced by one billing period.
BILLING_CYCLE_MONTHS: dict[BillingCycle, int] = {
    BillingCycle.MONTHLY: 1,
    BillingCycle.QUARTERLY: 3,
    BillingCycle.HALF_YEARLY: 6,
    BillingCycle.YEARLY: 12,
}


def app_tz() -> ZoneInfo:
    return ZoneInfo(get_settings().app_timezone)


def now_local() -> datetime:
    return datetime.now(app_tz())


def today_local() -> date:
    """Today's date in IST - NOT the server's local date (servers usually run UTC)."""
    return now_local().date()


def add_billing_cycle(current: date, cycle: BillingCycle | str) -> date:
    """Advance a renewal date by one billing cycle using *calendar* months.

    15 Jan + Monthly -> 15 Feb, + Quarterly -> 15 Apr, + Half-Yearly -> 15 Jul,
    + Yearly -> 15 Jan next year. When the target month is shorter, the day is
    clamped to the month's last day (31 Jan + 1 month -> 28/29 Feb), which is the
    standard behaviour of billing systems and of dateutil.relativedelta.
    """
    months = BILLING_CYCLE_MONTHS[BillingCycle(cycle)]
    return current + relativedelta(months=months)
