import { useMemo, useState } from "react";
import { ApiError } from "../../lib/api";
import { BILLING_CYCLES, SUBSCRIPTION_CATEGORIES, SUBSCRIPTION_STATUSES } from "../../lib/constants";
import { formatINR, todayIST } from "../../lib/format";
import { validateSubscription, type Errors, type SubscriptionFormValues } from "../../lib/validation";
import type { Subscription } from "../../types";
import { Field, SelectInput, TextArea, TextInput, Toggle } from "../ui/Field";

const MONTHS: Record<string, number> = { Monthly: 1, Quarterly: 3, "Half-Yearly": 6, Yearly: 12 };

export const emptySubscription = (): SubscriptionFormValues => ({
  subscription_name: "", service_provider: "", subscription_category: "Productivity Software", subscription_cost: "",
  billing_cycle: "Monthly", subscription_start_date: todayIST(), next_renewal_date: "", total_licenses: "1",
  used_licenses: "0", subscription_status: "Active", auto_renewal: true, notes: "",
});

export const subscriptionToForm = (s: Subscription): SubscriptionFormValues => ({
  subscription_name: s.subscription_name, service_provider: s.service_provider, subscription_category: s.subscription_category,
  subscription_cost: s.subscription_cost.toFixed(2), billing_cycle: s.billing_cycle, subscription_start_date: s.subscription_start_date,
  next_renewal_date: s.next_renewal_date, total_licenses: String(s.total_licenses), used_licenses: String(s.used_licenses),
  subscription_status: s.subscription_status, auto_renewal: s.auto_renewal, notes: s.notes ?? "",
});

function toBody(v: SubscriptionFormValues): Record<string, unknown> {
  return {
    subscription_name: v.subscription_name.trim(), service_provider: v.service_provider.trim(),
    subscription_category: v.subscription_category, subscription_cost: v.subscription_cost.trim(), billing_cycle: v.billing_cycle,
    subscription_start_date: v.subscription_start_date, next_renewal_date: v.next_renewal_date,
    total_licenses: Number(v.total_licenses), used_licenses: Number(v.used_licenses || 0),
    subscription_status: v.subscription_status, auto_renewal: v.auto_renewal, notes: v.notes.trim() || null,
  };
}

interface Props {
  id: string;
  initial: SubscriptionFormValues;
  mode: "create" | "edit";
  onSubmit: (body: Record<string, unknown>) => Promise<void>;
}

export function SubscriptionForm({ id, initial, mode, onSubmit }: Props) {
  const [v, setV] = useState(initial);
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string>();

  const set = <K extends keyof SubscriptionFormValues>(k: K, value: SubscriptionFormValues[K]) => {
    setV((s) => ({ ...s, [k]: value }));
    setErrors((e) => ({ ...e, [k]: "" }));
  };

  // live preview of the business calculations (backend recomputes authoritatively)
  const preview = useMemo(() => {
    const cost = Number(v.subscription_cost);
    const total = Number(v.total_licenses);
    const used = Number(v.used_licenses || 0);
    if (!(cost > 0) || !MONTHS[v.billing_cycle]) return null;
    const monthly = cost / MONTHS[v.billing_cycle];
    const util = total > 0 ? (used / total) * 100 : 0;
    return { monthly, annual: cost * (12 / MONTHS[v.billing_cycle]), util, unusedCost: total > 0 ? monthly * Math.max(total - used, 0) / total : 0 };
  }, [v.subscription_cost, v.billing_cycle, v.total_licenses, v.used_licenses]);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(undefined);
    const errs = validateSubscription(v);
    setErrors(errs);
    if (Object.values(errs).some(Boolean)) return setFormError("Please fix the highlighted fields.");

    let body = toBody(v);
    if (mode === "edit") {
      const before = toBody(initial);
      body = Object.fromEntries(Object.entries(body).filter(([k, val]) => val !== before[k]));
    }
    try {
      await onSubmit(body);
    } catch (err) {
      if (err instanceof ApiError) { setErrors(err.fieldErrors); setFormError(err.message); }
      else setFormError("Unexpected error. Please try again.");
    }
  };

  return (
    <form id={id} onSubmit={submit} noValidate className="space-y-6">
      {formError && <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700" role="alert">{formError}</div>}

      <fieldset>
        <legend className="mb-3 text-sm font-semibold text-slate-900">Service</legend>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Subscription name" name="subscription_name" error={errors.subscription_name} required>
            <TextInput name="subscription_name" value={v.subscription_name} invalid={!!errors.subscription_name} onChange={(e) => set("subscription_name", e.target.value)} placeholder="e.g. GitHub Team" />
          </Field>
          <Field label="Service provider" name="service_provider" error={errors.service_provider} required>
            <TextInput name="service_provider" value={v.service_provider} invalid={!!errors.service_provider} onChange={(e) => set("service_provider", e.target.value)} placeholder="e.g. GitHub" />
          </Field>
          <Field label="Category" name="subscription_category" error={errors.subscription_category} required>
            <SelectInput name="subscription_category" value={v.subscription_category} options={SUBSCRIPTION_CATEGORIES} onChange={(e) => set("subscription_category", e.target.value)} />
          </Field>
          <Field label="Status" name="subscription_status" hint="Cancelled & Expired are excluded from expense totals.">
            <SelectInput name="subscription_status" value={v.subscription_status} options={SUBSCRIPTION_STATUSES} onChange={(e) => set("subscription_status", e.target.value)} />
          </Field>
        </div>
      </fieldset>

      <fieldset>
        <legend className="mb-3 text-sm font-semibold text-slate-900">Billing</legend>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Field label="Cost per cycle (₹)" name="subscription_cost" error={errors.subscription_cost} required>
            <TextInput name="subscription_cost" type="number" min="0.01" step="0.01" inputMode="decimal" value={v.subscription_cost} invalid={!!errors.subscription_cost} onChange={(e) => set("subscription_cost", e.target.value)} placeholder="0.00" />
          </Field>
          <Field label="Billing cycle" name="billing_cycle" error={errors.billing_cycle} required>
            <SelectInput name="billing_cycle" value={v.billing_cycle} options={BILLING_CYCLES} onChange={(e) => set("billing_cycle", e.target.value)} />
          </Field>
          <Field label="Start date" name="subscription_start_date" error={errors.subscription_start_date} required>
            <TextInput name="subscription_start_date" type="date" value={v.subscription_start_date} invalid={!!errors.subscription_start_date} onChange={(e) => set("subscription_start_date", e.target.value)} />
          </Field>
          <Field label="Next renewal date" name="next_renewal_date" error={errors.next_renewal_date} required>
            <TextInput name="next_renewal_date" type="date" min={v.subscription_start_date || undefined} value={v.next_renewal_date} invalid={!!errors.next_renewal_date} onChange={(e) => set("next_renewal_date", e.target.value)} />
          </Field>
        </div>
        <div className="mt-4"><Toggle name="auto_renewal" checked={v.auto_renewal} onChange={(c) => set("auto_renewal", c)} label="Auto-renewal enabled (informational)" /></div>
      </fieldset>

      <fieldset>
        <legend className="mb-3 text-sm font-semibold text-slate-900">Licenses</legend>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Purchased licenses" name="total_licenses" error={errors.total_licenses} required>
            <TextInput name="total_licenses" type="number" min="1" step="1" value={v.total_licenses} invalid={!!errors.total_licenses} onChange={(e) => set("total_licenses", e.target.value)} />
          </Field>
          <Field label="Used licenses" name="used_licenses" error={errors.used_licenses} required>
            <TextInput name="used_licenses" type="number" min="0" step="1" value={v.used_licenses} invalid={!!errors.used_licenses} onChange={(e) => set("used_licenses", e.target.value)} />
          </Field>
        </div>
      </fieldset>

      {preview && (
        <div className="grid grid-cols-2 gap-3 rounded-xl border border-brand-100 bg-brand-50/50 p-4 text-sm sm:grid-cols-4">
          <div><div className="text-xs text-slate-500">Monthly equivalent</div><div className="num font-semibold text-slate-900">{formatINR(preview.monthly)}</div></div>
          <div><div className="text-xs text-slate-500">Annual equivalent</div><div className="num font-semibold text-slate-900">{formatINR(preview.annual)}</div></div>
          <div><div className="text-xs text-slate-500">Utilization</div><div className={`num font-semibold ${preview.util < 50 ? "text-rose-600" : "text-slate-900"}`}>{preview.util.toFixed(1)}%</div></div>
          <div><div className="text-xs text-slate-500">Unused cost / month</div><div className="num font-semibold text-slate-900">{formatINR(preview.unusedCost)}</div></div>
        </div>
      )}

      <Field label="Additional notes" name="notes">
        <TextArea name="notes" value={v.notes} onChange={(e) => set("notes", e.target.value)} maxLength={2000} placeholder="Owner, purpose, contract details…" />
      </Field>
    </form>
  );
}
