"""Unit tests for pure business logic (no HTTP, no DB)."""

from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.core import timeutils
from app.core.timeutils import add_billing_cycle
from app.services import finance


# ---------------------------------------------------------------- renewal dates
@pytest.mark.parametrize(
    ("cycle", "expected"),
    [
        ("Monthly", date(2027, 2, 15)),
        ("Quarterly", date(2027, 4, 15)),
        ("Half-Yearly", date(2027, 7, 15)),
        ("Yearly", date(2028, 1, 15)),
    ],
)
def test_renewal_examples_from_brief(cycle, expected):
    assert add_billing_cycle(date(2027, 1, 15), cycle) == expected


@pytest.mark.parametrize(
    ("current", "cycle", "expected"),
    [
        (date(2027, 1, 31), "Monthly", date(2027, 2, 28)),      # clamp to month end
        (date(2028, 1, 31), "Monthly", date(2028, 2, 29)),      # leap year
        (date(2027, 8, 31), "Half-Yearly", date(2028, 2, 29)),
        (date(2028, 2, 29), "Yearly", date(2029, 2, 28)),
        (date(2027, 11, 30), "Quarterly", date(2028, 2, 29)),
        (date(2027, 12, 15), "Monthly", date(2028, 1, 15)),     # year rollover
    ],
)
def test_renewal_is_calendar_based_not_fixed_days(current, cycle, expected):
    assert add_billing_cycle(current, cycle) == expected


def test_today_uses_ist_not_utc(monkeypatch):
    # 31 Dec 2026 19:00 UTC == 1 Jan 2027 00:30 IST
    fixed_utc = datetime(2026, 12, 31, 19, 0, tzinfo=timezone.utc)

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed_utc.astimezone(tz) if tz else fixed_utc

    monkeypatch.setattr(timeutils, "datetime", FrozenDateTime)
    assert timeutils.today_local() == date(2027, 1, 1)


# ---------------------------------------------------------------- expenses
def test_monthly_and_annual_equivalents():
    assert finance.monthly_equivalent(Decimal("10000"), "Monthly") == Decimal("10000")
    assert finance.monthly_equivalent(Decimal("30000"), "Quarterly") == Decimal("10000")
    assert finance.monthly_equivalent(Decimal("60000"), "Half-Yearly") == Decimal("10000")
    assert finance.monthly_equivalent(Decimal("24000"), "Yearly") == Decimal("2000")

    assert finance.annual_equivalent(Decimal("10000"), "Monthly") == Decimal("120000")
    assert finance.annual_equivalent(Decimal("30000"), "Quarterly") == Decimal("120000")
    assert finance.annual_equivalent(Decimal("60000"), "Half-Yearly") == Decimal("120000")
    assert finance.annual_equivalent(Decimal("24000"), "Yearly") == Decimal("24000")


def test_brief_worked_example_totals():
    subs = [(Decimal("10000"), "Monthly"), (Decimal("24000"), "Yearly"), (Decimal("30000"), "Quarterly")]
    monthly = finance.total(finance.monthly_equivalent(c, b) for c, b in subs)
    annual = finance.total(finance.annual_equivalent(c, b) for c, b in subs)
    assert finance.money(monthly) == Decimal("22000.00")
    assert finance.money(annual) == Decimal("264000.00")


def test_totals_round_once_not_per_item():
    # 3 x (1000/3) = 1000.00 exactly; per-item rounding would give 999.99
    items = [finance.monthly_equivalent(Decimal("1000"), "Quarterly")] * 3
    assert finance.money(finance.total(items)) == Decimal("1000.00")


def test_money_rounds_half_up():
    assert finance.money(Decimal("10.005")) == Decimal("10.01")
    assert finance.money(Decimal("124.91666")) == Decimal("124.92")


def test_only_active_counts_toward_expenses():
    assert finance.counts_toward_expenses("Active")
    assert not finance.counts_toward_expenses("Expired")
    assert not finance.counts_toward_expenses("Cancelled")


# ---------------------------------------------------------------- licenses
def test_license_utilization_example_from_brief():
    assert finance.license_utilization(20, 12) == Decimal("60")
    assert finance.unused_licenses(20, 12) == 8
    assert not finance.is_low_utilization(20, 12)


def test_low_utilization_threshold_is_strictly_below_50():
    assert finance.is_low_utilization(10, 4)
    assert not finance.is_low_utilization(10, 5)


def test_unused_license_cost():
    # monthly eq 10,000 x 8/20 = 4,000
    assert finance.unused_license_monthly_cost(Decimal("10000"), "Monthly", 20, 12) == Decimal("4000")
    # yearly 24,000 -> 2,000/month x 8/20 = 800
    assert finance.unused_license_monthly_cost(Decimal("24000"), "Yearly", 20, 12) == Decimal("800")
    assert finance.unused_license_monthly_cost(Decimal("24000"), "Yearly", 20, 20) == Decimal("0")
