"""Domain enumerations. Values match the brief exactly and the DB CHECK constraints."""

from enum import StrEnum


class EmploymentStatus(StrEnum):
    ACTIVE = "Active"
    INACTIVE = "Inactive"


class AssetCategory(StrEnum):
    LAPTOP = "Laptop"
    DESKTOP = "Desktop"
    MOBILE_PHONE = "Mobile Phone"
    MONITOR = "Monitor"
    NETWORKING_EQUIPMENT = "Networking Equipment"
    ACCESSORIES = "Accessories"
    OTHER = "Other"


class AssetStatus(StrEnum):
    AVAILABLE = "Available"
    ASSIGNED = "Assigned"
    UNDER_MAINTENANCE = "Under Maintenance"
    RETIRED = "Retired"


class SubscriptionCategory(StrEnum):
    PRODUCTIVITY_SOFTWARE = "Productivity Software"
    CLOUD_INFRASTRUCTURE = "Cloud Infrastructure"
    ARTIFICIAL_INTELLIGENCE = "Artificial Intelligence"
    DEVELOPER_TOOLS = "Developer Tools"
    SECURITY = "Security"
    DOMAIN_AND_HOSTING = "Domain and Hosting"
    COMMUNICATION = "Communication"
    OTHER = "Other"


class BillingCycle(StrEnum):
    MONTHLY = "Monthly"
    QUARTERLY = "Quarterly"
    HALF_YEARLY = "Half-Yearly"
    YEARLY = "Yearly"


class SubscriptionStatus(StrEnum):
    ACTIVE = "Active"
    EXPIRED = "Expired"
    CANCELLED = "Cancelled"


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


def sql_in(enum_cls: type[StrEnum]) -> str:
    """Render an enum as a SQL IN-list, used to build CHECK constraints."""
    return ", ".join(f"'{m.value}'" for m in enum_cls)
