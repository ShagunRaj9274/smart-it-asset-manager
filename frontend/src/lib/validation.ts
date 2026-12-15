// Client-side validation that mirrors the backend rules, so users get instant feedback.
// The backend remains the source of truth and re-validates everything.

import { todayIST } from "./format";

export type Errors = Record<string, string>;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const CODE_RE = /^[A-Za-z0-9][A-Za-z0-9_-]*$/;

const required = (v: unknown) => v === undefined || v === null || String(v).trim() === "";

export interface EmployeeFormValues {
  employee_id: string;
  employee_name: string;
  email: string;
  department: string;
  employment_status: string;
}

export function validateEmployee(v: EmployeeFormValues): Errors {
  const e: Errors = {};
  if (required(v.employee_id)) e.employee_id = "Employee ID is required.";
  else if (!CODE_RE.test(v.employee_id.trim()) || v.employee_id.trim().length < 2)
    e.employee_id = "Use letters, numbers, '-' or '_' (min 2 chars).";
  if (required(v.employee_name)) e.employee_name = "Name is required.";
  if (required(v.email)) e.email = "Email is required.";
  else if (!EMAIL_RE.test(v.email.trim())) e.email = "Enter a valid email address.";
  if (required(v.department)) e.department = "Department is required.";
  return e;
}

export interface AssetFormValues {
  asset_code: string;
  asset_name: string;
  asset_category: string;
  brand: string;
  model: string;
  serial_number: string;
  purchase_date: string;
  purchase_price: string;
  warranty_expiry_date: string;
  asset_status: string;
  assigned_employee_id: string;
  notes: string;
}

export function validateAsset(v: AssetFormValues): Errors {
  const e: Errors = {};
  (["asset_code", "asset_name", "asset_category", "brand", "model", "serial_number"] as const).forEach((k) => {
    if (required(v[k])) e[k] = "This field is required.";
  });
  if (required(v.purchase_date)) e.purchase_date = "Purchase date is required.";
  else if (v.purchase_date > todayIST()) e.purchase_date = "Purchase date cannot be in the future.";
  const price = Number(v.purchase_price);
  if (required(v.purchase_price)) e.purchase_price = "Purchase price is required.";
  else if (!Number.isFinite(price) || price <= 0) e.purchase_price = "Purchase price must be greater than zero.";
  else if (!/^\d+(\.\d{1,2})?$/.test(v.purchase_price.trim())) e.purchase_price = "Use at most 2 decimal places.";
  if (required(v.warranty_expiry_date)) e.warranty_expiry_date = "Warranty expiry date is required.";
  else if (v.purchase_date && v.warranty_expiry_date < v.purchase_date)
    e.warranty_expiry_date = "Warranty expiry cannot be earlier than the purchase date.";
  return e;
}

export interface SubscriptionFormValues {
  subscription_name: string;
  service_provider: string;
  subscription_category: string;
  subscription_cost: string;
  billing_cycle: string;
  subscription_start_date: string;
  next_renewal_date: string;
  total_licenses: string;
  used_licenses: string;
  subscription_status: string;
  auto_renewal: boolean;
  notes: string;
}

export function validateSubscription(v: SubscriptionFormValues): Errors {
  const e: Errors = {};
  (["subscription_name", "service_provider", "subscription_category", "billing_cycle"] as const).forEach((k) => {
    if (required(v[k])) e[k] = "This field is required.";
  });
  const cost = Number(v.subscription_cost);
  if (required(v.subscription_cost)) e.subscription_cost = "Cost is required.";
  else if (!Number.isFinite(cost) || cost <= 0) e.subscription_cost = "Subscription cost must be greater than zero.";
  else if (!/^\d+(\.\d{1,2})?$/.test(v.subscription_cost.trim())) e.subscription_cost = "Use at most 2 decimal places.";

  const total = Number(v.total_licenses);
  const used = Number(v.used_licenses || 0);
  if (required(v.total_licenses)) e.total_licenses = "Number of licenses is required.";
  else if (!Number.isInteger(total) || total <= 0) e.total_licenses = "Must be a whole number greater than zero.";
  if (!Number.isInteger(used) || used < 0) e.used_licenses = "Must be a whole number, 0 or more.";
  else if (!e.total_licenses && used > total) e.used_licenses = "Used licenses cannot exceed purchased licenses.";

  if (required(v.subscription_start_date)) e.subscription_start_date = "Start date is required.";
  if (required(v.next_renewal_date)) e.next_renewal_date = "Next renewal date is required.";
  else if (v.subscription_start_date && v.next_renewal_date < v.subscription_start_date)
    e.next_renewal_date = "Renewal date cannot be earlier than the start date.";
  return e;
}
