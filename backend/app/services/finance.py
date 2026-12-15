"""Pure financial calculations. No database, no I/O - trivially unit-testable.

Precision policy
----------------
* All arithmetic uses ``decimal.Decimal`` (never float).
* Intermediate values are kept at full precision; rounding to paise
  (2 dp, ROUND_HALF_UP) happens only when a value is presented. Totals are
  computed by summing unrounded values and rounding once, so a total never
  drifts from the sum of its parts by accumulated rounding error.
"""

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal

from app.core.enums import BillingCycle, SubscriptionStatus

PAISE = Decimal("0.01")
HUNDRED = Decimal("100")
LOW_UTILIZATION_THRESHOLD = Decimal("50")

# Number of months covered by one payment.
_MONTHS_PER_CYCLE: dict[BillingCycle, int] = {
    BillingCycle.MONTHLY: 1,
    BillingCycle.QUARTERLY: 3,
    BillingCycle.HALF_YEARLY: 6,
    BillingCycle.YEARLY: 12,
}


def money(value: Decimal | int | float) -> Decimal:
    """Round to 2 decimal places, half-up (how INR amounts are normally rounded)."""
    return Decimal(str(value)).quantize(PAISE, rounding=ROUND_HALF_UP)


def monthly_equivalent(cost: Decimal, cycle: BillingCycle | str) -> Decimal:
    """Monthly ÷ 1, Quarterly ÷ 3, Half-Yearly ÷ 6, Yearly ÷ 12 (unrounded)."""
    return Decimal(cost) / _MONTHS_PER_CYCLE[BillingCycle(cycle)]


def annual_equivalent(cost: Decimal, cycle: BillingCycle | str) -> Decimal:
    """Monthly × 12, Quarterly × 4, Half-Yearly × 2, Yearly × 1 (exact)."""
    return Decimal(cost) * (12 // _MONTHS_PER_CYCLE[BillingCycle(cycle)])


def counts_toward_expenses(status: SubscriptionStatus | str) -> bool:
    """Cancelled and Expired subscriptions are excluded from recurring expenses."""
    return SubscriptionStatus(status) == SubscriptionStatus.ACTIVE


def unused_licenses(total: int, used: int) -> int:
    return max(total - used, 0)


def license_utilization(total: int, used: int) -> Decimal:
    """(used / purchased) × 100, unrounded. Returns 0 if total is 0 (guarded by DB anyway)."""
    if total <= 0:
        return Decimal(0)
    return Decimal(used) / Decimal(total) * HUNDRED


def is_low_utilization(total: int, used: int) -> bool:
    return license_utilization(total, used) < LOW_UTILIZATION_THRESHOLD


def unused_license_monthly_cost(cost: Decimal, cycle: BillingCycle | str, total: int, used: int) -> Decimal:
    """Monthly equivalent × (unused / purchased). An allocation, not guaranteed savings."""
    if total <= 0:
        return Decimal(0)
    return monthly_equivalent(cost, cycle) * Decimal(unused_licenses(total, used)) / Decimal(total)


def percentage(part: Decimal, whole: Decimal) -> float:
    if not whole:
        return 0.0
    return float((Decimal(part) / Decimal(whole) * HUNDRED).quantize(PAISE, rounding=ROUND_HALF_UP))


def total(values: Iterable[Decimal]) -> Decimal:
    return sum(values, Decimal(0))
