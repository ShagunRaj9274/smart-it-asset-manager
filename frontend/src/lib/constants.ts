import type {
  AssetCategory, AssetStatus, BillingCycle, EmploymentStatus, SubscriptionCategory, SubscriptionStatus,
} from "../types";

export const EMPLOYMENT_STATUSES: EmploymentStatus[] = ["Active", "Inactive"];

export const ASSET_CATEGORIES: AssetCategory[] = [
  "Laptop", "Desktop", "Mobile Phone", "Monitor", "Networking Equipment", "Accessories", "Other",
];
export const ASSET_STATUSES: AssetStatus[] = ["Available", "Assigned", "Under Maintenance", "Retired"];
/** Statuses a user can set directly ("Assigned" only happens through the assign action). */
export const SETTABLE_ASSET_STATUSES: AssetStatus[] = ["Available", "Under Maintenance", "Retired"];

export const SUBSCRIPTION_CATEGORIES: SubscriptionCategory[] = [
  "Productivity Software", "Cloud Infrastructure", "Artificial Intelligence", "Developer Tools",
  "Security", "Domain and Hosting", "Communication", "Other",
];
export const BILLING_CYCLES: BillingCycle[] = ["Monthly", "Quarterly", "Half-Yearly", "Yearly"];
export const SUBSCRIPTION_STATUSES: SubscriptionStatus[] = ["Active", "Expired", "Cancelled"];

export const DEPARTMENT_SUGGESTIONS = [
  "Engineering", "Product", "Design", "Finance", "Operations", "Sales", "Marketing", "HR", "Legal", "Support",
];

// Validated categorical palette (CVD-safe in this fixed order - never cycle or re-order).
export const CHART_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
/** Single hue for magnitude charts (one series = one colour, no legend needed). */
export const MAGNITUDE_COLOR = "#257de0";

export const STATUS_COLORS: Record<string, string> = {
  Assigned: "#257de0",
  Available: "#00b894",
  "Under Maintenance": "#f2a600",
  Retired: "#94a3b8",
};
