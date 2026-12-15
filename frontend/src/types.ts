// Types mirror the backend response schemas (see backend/app/schemas).

export type EmploymentStatus = "Active" | "Inactive";
export type AssetCategory =
  | "Laptop" | "Desktop" | "Mobile Phone" | "Monitor" | "Networking Equipment" | "Accessories" | "Other";
export type AssetStatus = "Available" | "Assigned" | "Under Maintenance" | "Retired";
export type SubscriptionCategory =
  | "Productivity Software" | "Cloud Infrastructure" | "Artificial Intelligence" | "Developer Tools"
  | "Security" | "Domain and Hosting" | "Communication" | "Other";
export type BillingCycle = "Monthly" | "Quarterly" | "Half-Yearly" | "Yearly";
export type SubscriptionStatus = "Active" | "Expired" | "Cancelled";

export interface PageMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface Paginated<T> {
  data: T[];
  meta: PageMeta;
}

export interface EmployeeBrief {
  id: number;
  employee_id: string;
  employee_name: string;
  department: string;
  employment_status: EmploymentStatus;
}

export interface Employee extends EmployeeBrief {
  email: string;
  assigned_asset_count: number;
  created_at: string;
  updated_at: string;
}

export interface EmployeeAssignment {
  id: number;
  asset_id: number;
  asset_code: string;
  asset_name: string;
  assigned_at: string;
  unassigned_at: string | null;
  notes: string | null;
}

export interface Asset {
  id: number;
  asset_code: string;
  asset_name: string;
  asset_category: AssetCategory;
  brand: string;
  model: string;
  serial_number: string;
  purchase_date: string;
  purchase_price: number;
  warranty_expiry_date: string;
  asset_status: AssetStatus;
  assigned_employee_id: number | null;
  assigned_employee: EmployeeBrief | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
  days_to_warranty_expiry: number;
  warranty_status: "active" | "expiring_soon" | "expired";
}

export interface AssetAssignment {
  id: number;
  employee: EmployeeBrief;
  assigned_at: string;
  unassigned_at: string | null;
  notes: string | null;
}

export interface AssetDetail extends Asset {
  assignment_history: AssetAssignment[];
}

export interface Subscription {
  id: number;
  subscription_name: string;
  service_provider: string;
  subscription_category: SubscriptionCategory;
  subscription_cost: number;
  billing_cycle: BillingCycle;
  subscription_start_date: string;
  next_renewal_date: string;
  total_licenses: number;
  used_licenses: number;
  subscription_status: SubscriptionStatus;
  auto_renewal: boolean;
  notes: string | null;
  created_at: string;
  updated_at: string;
  monthly_equivalent_cost: number;
  annual_equivalent_cost: number;
  unused_licenses: number;
  license_utilization: number;
  low_utilization: boolean;
  estimated_unused_license_cost: number;
  included_in_expenses: boolean;
  days_until_renewal: number;
  renewal_due_soon: boolean;
  renewal_overdue: boolean;
  projected_next_renewal_date: string;
}

export interface Renewal {
  id: number;
  previous_renewal_date: string;
  new_renewal_date: string;
  billing_cycle: BillingCycle;
  amount: number;
  renewed_at: string;
}

export interface SubscriptionDetail extends Subscription {
  renewal_history: Renewal[];
}

export interface DashboardSummary {
  as_of: string;
  timezone: string;
  alert_window_days: number;
  assets: {
    total: number;
    assigned: number;
    available: number;
    under_maintenance: number;
    retired: number;
    total_purchase_value: number;
    warranty_expiring_soon: number;
  };
  subscriptions: {
    total: number;
    active: number;
    monthly_expense: number;
    annual_expense: number;
    renewing_soon: number;
    overdue_renewals: number;
  };
  licenses: {
    total_purchased: number;
    total_used: number;
    total_unused: number;
    unused_monthly_cost: number;
    overall_utilization: number;
    low_utilization_subscriptions: number;
  };
  budget: {
    monthly_budget: number | null;
    monthly_expense: number;
    remaining: number | null;
    utilization_pct: number | null;
    over_budget: boolean;
  };
}

export interface ExpenseGroup {
  name: string;
  subscription_count: number;
  monthly_equivalent: number;
  annual_equivalent: number;
  share_pct: number;
}

export interface ExpenseBreakdown {
  totals: { active_subscriptions: number; monthly_equivalent: number; annual_equivalent: number };
  by_category: ExpenseGroup[];
  by_provider: ExpenseGroup[];
  by_billing_cycle: ExpenseGroup[];
  items: {
    id: number;
    subscription_name: string;
    service_provider: string;
    subscription_category: string;
    billing_cycle: string;
    subscription_cost: number;
    monthly_equivalent: number;
    annual_equivalent: number;
  }[];
}

export interface UpcomingRenewal {
  id: number;
  subscription_name: string;
  service_provider: string;
  subscription_category: string;
  billing_cycle: BillingCycle;
  subscription_cost: number;
  next_renewal_date: string;
  days_until_renewal: number;
  auto_renewal: boolean;
}

export interface WarrantyExpiring {
  id: number;
  asset_code: string;
  asset_name: string;
  asset_category: string;
  asset_status: AssetStatus;
  assigned_employee_name: string | null;
  warranty_expiry_date: string;
  days_remaining: number;
}

export interface DistributionSlice {
  name: string;
  count: number;
  value: number;
}

export interface LicenseUtilizationRow {
  id: number;
  subscription_name: string;
  total_licenses: number;
  used_licenses: number;
  unused_licenses: number;
  utilization_pct: number;
  low_utilization: boolean;
  estimated_unused_cost: number;
}

export interface Recommendation {
  type: string;
  severity: "high" | "medium" | "low";
  title: string;
  description: string;
  entity_type: "subscription" | "asset" | "employee";
  entity_id: number;
  estimated_monthly_saving: number | null;
}
