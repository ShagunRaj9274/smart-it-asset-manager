import clsx from "clsx";
import { Pencil, RefreshCw, Save } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import toast from "react-hot-toast";
import { useParams } from "react-router-dom";
import { useRenewSubscription, useSubscription, useUpdateSubscription } from "../api/hooks";
import { SubscriptionForm, subscriptionToForm } from "../components/forms/SubscriptionForm";
import { Badge, StatusBadge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Field, SelectInput, TextInput, Toggle } from "../components/ui/Field";
import { Card, DetailItem, PageHeader, UtilizationBar } from "../components/ui/Layout";
import { ConfirmDialog, Modal } from "../components/ui/Modal";
import { EmptyState, ErrorState, Spinner } from "../components/ui/States";
import { ApiError } from "../lib/api";
import { SUBSCRIPTION_STATUSES } from "../lib/constants";
import { formatDate, formatDateTime, formatINR, relativeDays } from "../lib/format";
import type { SubscriptionDetail as SubscriptionDetailT } from "../types";

function Metric({ label, value, hint, tone }: { label: string; value: ReactNode; hint?: ReactNode; tone?: "red" }) {
  return (
    <div className="card p-4">
      <div className="text-[13px] font-medium text-slate-500">{label}</div>
      <div className={clsx("num mt-1 text-xl font-semibold", tone === "red" ? "text-rose-600" : "text-slate-900")}>{value}</div>
      {hint && <div className="mt-0.5 text-xs text-slate-500">{hint}</div>}
    </div>
  );
}

/** Quick actions: status, cost, license usage, renewal date, auto-renewal. */
function QuickUpdate({ s }: { s: SubscriptionDetailT }) {
  const update = useUpdateSubscription(s.id);
  const [status, setStatus] = useState(s.subscription_status);
  const [cost, setCost] = useState(s.subscription_cost.toFixed(2));
  const [used, setUsed] = useState(String(s.used_licenses));
  const [total, setTotal] = useState(String(s.total_licenses));
  const [renewal, setRenewal] = useState(s.next_renewal_date);
  const [errors, setErrors] = useState<Record<string, string>>({});
  useEffect(() => {
    setStatus(s.subscription_status); setCost(s.subscription_cost.toFixed(2)); setUsed(String(s.used_licenses));
    setTotal(String(s.total_licenses)); setRenewal(s.next_renewal_date); setErrors({});
  }, [s]);

  const run = async (body: Record<string, unknown>) => {
    try {
      const res = await update.mutateAsync(body);
      toast.success(res.message ?? "Updated");
      setErrors({});
    } catch (e) {
      if (e instanceof ApiError) { setErrors(e.fieldErrors); toast.error(e.message); } else toast.error("Update failed");
    }
  };

  const saveLicenses = () => {
    const t = Number(total), u = Number(used);
    if (!Number.isInteger(t) || t <= 0) return setErrors({ total_licenses: "Must be a whole number > 0." });
    if (!Number.isInteger(u) || u < 0) return setErrors({ used_licenses: "Must be a whole number ≥ 0." });
    if (u > t) return setErrors({ used_licenses: "Used licenses cannot exceed purchased licenses." });
    run({ total_licenses: t, used_licenses: u });
  };

  return (
    <Card title="Quick update">
      <div className="space-y-5">
        <Field label="Subscription status" name="qs_status" hint="Cancelled / Expired subscriptions are excluded from expenses.">
          <div className="flex gap-2">
            <SelectInput name="qs_status" value={status} options={SUBSCRIPTION_STATUSES} onChange={(e) => setStatus(e.target.value as typeof status)} />
            <Button variant="secondary" disabled={status === s.subscription_status} loading={update.isPending} onClick={() => run({ subscription_status: status })}>Apply</Button>
          </div>
        </Field>

        <Field label="Cost per cycle (₹)" name="qs_cost" error={errors.subscription_cost}>
          <div className="flex gap-2">
            <TextInput name="qs_cost" type="number" min="0.01" step="0.01" value={cost} invalid={!!errors.subscription_cost} onChange={(e) => setCost(e.target.value)} />
            <Button variant="secondary" icon={<Save className="h-4 w-4" />} disabled={Number(cost) === s.subscription_cost}
              onClick={() => (Number(cost) > 0 ? run({ subscription_cost: cost }) : setErrors({ subscription_cost: "Cost must be greater than zero." }))}>Save</Button>
          </div>
        </Field>

        <div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Used licenses" name="qs_used" error={errors.used_licenses}>
              <TextInput name="qs_used" type="number" min="0" value={used} invalid={!!errors.used_licenses} onChange={(e) => setUsed(e.target.value)} />
            </Field>
            <Field label="Purchased" name="qs_total" error={errors.total_licenses}>
              <TextInput name="qs_total" type="number" min="1" value={total} invalid={!!errors.total_licenses} onChange={(e) => setTotal(e.target.value)} />
            </Field>
          </div>
          <Button variant="secondary" size="sm" className="mt-2" disabled={used === String(s.used_licenses) && total === String(s.total_licenses)} onClick={saveLicenses}>Update license usage</Button>
        </div>

        <Field label="Next renewal date" name="qs_renewal" error={errors.next_renewal_date}>
          <div className="flex gap-2">
            <TextInput name="qs_renewal" type="date" min={s.subscription_start_date} value={renewal} invalid={!!errors.next_renewal_date} onChange={(e) => setRenewal(e.target.value)} />
            <Button variant="secondary" disabled={renewal === s.next_renewal_date || !renewal} onClick={() => run({ next_renewal_date: renewal })}>Save</Button>
          </div>
        </Field>

        <Toggle name="qs_auto" checked={s.auto_renewal} onChange={(c) => run({ auto_renewal: c })} label={`Auto-renewal ${s.auto_renewal ? "enabled" : "disabled"}`} />
      </div>
    </Card>
  );
}

export default function SubscriptionDetail() {
  const id = Number(useParams().id);
  const query = useSubscription(id);
  const update = useUpdateSubscription(id);
  const renew = useRenewSubscription(id);
  const [editing, setEditing] = useState(false);
  const [confirmRenew, setConfirmRenew] = useState(false);

  if (query.isLoading) return <Spinner label="Loading subscription…" />;
  if (query.isError || !query.data)
    return <><PageHeader title="Subscription" back={{ to: "/subscriptions", label: "Subscriptions" }} /><div className="card"><ErrorState error={query.error} onRetry={() => query.refetch()} /></div></>;

  const s = query.data;
  const isActive = s.subscription_status === "Active";

  const doRenew = async () => {
    try {
      const res = await renew.mutateAsync();
      toast.success(res.message ?? "Renewed");
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Renewal failed");
    } finally {
      setConfirmRenew(false);
    }
  };

  return (
    <>
      <PageHeader
        back={{ to: "/subscriptions", label: "Subscriptions" }}
        title={<span className="flex flex-wrap items-center gap-3">{s.subscription_name} <StatusBadge status={s.subscription_status} /></span>}
        subtitle={`${s.service_provider} · ${s.subscription_category} · billed ${s.billing_cycle.toLowerCase()}`}
        actions={
          <>
            <Button variant="secondary" icon={<Pencil className="h-4 w-4" />} onClick={() => setEditing(true)}>Edit details</Button>
            <Button variant="success" icon={<RefreshCw className="h-4 w-4" />} disabled={!isActive} title={isActive ? undefined : "Only Active subscriptions can be renewed"} onClick={() => setConfirmRenew(true)}>
              Renew
            </Button>
          </>
        }
      />

      {!s.included_in_expenses && (
        <div className="mb-4 rounded-xl border border-slate-200 bg-slate-100 px-4 py-3 text-sm text-slate-600">
          This subscription is <b>{s.subscription_status}</b>, so it is excluded from recurring expense calculations.
        </div>
      )}
      {s.renewal_overdue && (
        <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          The renewal date passed {Math.abs(s.days_until_renewal)} day(s) ago. Renew it or update its status.
        </div>
      )}

      <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Metric label="Monthly equivalent" value={formatINR(s.monthly_equivalent_cost)} hint={`${formatINR(s.subscription_cost)} / ${s.billing_cycle.toLowerCase()}`} />
        <Metric label="Annual equivalent" value={formatINR(s.annual_equivalent_cost)} />
        <Metric label="License utilization" value={`${s.license_utilization.toFixed(1)}%`} hint={`${s.used_licenses} used · ${s.unused_licenses} unused of ${s.total_licenses}`} tone={s.low_utilization ? "red" : undefined} />
        <Metric label="Est. unused license cost" value={formatINR(s.estimated_unused_license_cost)} hint="Per month · allocation, not guaranteed savings" tone={s.low_utilization ? "red" : undefined} />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <Card title="Subscription details">
            <dl className="grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-3">
              <DetailItem label="Service provider">{s.service_provider}</DetailItem>
              <DetailItem label="Category">{s.subscription_category}</DetailItem>
              <DetailItem label="Billing cycle">{s.billing_cycle}</DetailItem>
              <DetailItem label="Cost per cycle"><span className="num font-semibold">{formatINR(s.subscription_cost)}</span></DetailItem>
              <DetailItem label="Start date">{formatDate(s.subscription_start_date)}</DetailItem>
              <DetailItem label="Next renewal">
                <div>{formatDate(s.next_renewal_date)}</div>
                {isActive && <div className={clsx("text-xs", s.renewal_overdue ? "text-rose-600" : s.renewal_due_soon ? "text-amber-700" : "text-slate-500")}>{relativeDays(s.days_until_renewal)}</div>}
              </DetailItem>
              <DetailItem label="Auto-renewal">{s.auto_renewal ? <Badge tone="green">Enabled</Badge> : <Badge tone="amber">Disabled</Badge>}</DetailItem>
              <DetailItem label="Licenses"><UtilizationBar pct={s.license_utilization} low={s.low_utilization} /></DetailItem>
              <DetailItem label="Last updated">{formatDateTime(s.updated_at)}</DetailItem>
            </dl>
            {s.notes && <div className="mt-5 rounded-lg bg-slate-50 px-4 py-3 text-sm text-slate-600"><div className="mb-1 text-xs font-medium tracking-wide text-slate-500 uppercase">Notes</div>{s.notes}</div>}
          </Card>

          <Card title="Renewal history" subtitle="Every renewal recorded through the Renew action" bodyClass="p-0">
            {!s.renewal_history.length ? <EmptyState title="No renewals recorded yet" /> : (
              <div className="overflow-x-auto">
                <table className="min-w-full">
                  <thead className="bg-slate-50/70"><tr><th className="th">Renewed on</th><th className="th">Period moved</th><th className="th">Cycle</th><th className="th text-right">Amount</th></tr></thead>
                  <tbody className="divide-y divide-slate-100">
                    {s.renewal_history.map((r) => (
                      <tr key={r.id}>
                        <td className="td">{formatDateTime(r.renewed_at)}</td>
                        <td className="td">{formatDate(r.previous_renewal_date)} → <b>{formatDate(r.new_renewal_date)}</b></td>
                        <td className="td">{r.billing_cycle}</td>
                        <td className="td num text-right font-medium">{formatINR(r.amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>
        <QuickUpdate s={s} />
      </div>

      <ConfirmDialog
        open={confirmRenew}
        title={`Renew ${s.subscription_name}?`}
        tone="success"
        confirmLabel="Renew subscription"
        loading={renew.isPending}
        onConfirm={doRenew}
        onCancel={() => setConfirmRenew(false)}
        message={
          <div className="space-y-3">
            <p>The next renewal date moves forward by one <b>{s.billing_cycle.toLowerCase()}</b> billing cycle (calendar-based).</p>
            <div className="flex items-center justify-between rounded-lg bg-slate-50 px-4 py-3">
              <div><div className="text-xs text-slate-500">Current</div><div className="font-medium text-slate-900">{formatDate(s.next_renewal_date)}</div></div>
              <span className="text-slate-400">→</span>
              <div className="text-right"><div className="text-xs text-slate-500">New</div><div className="font-semibold text-emerald-700">{formatDate(s.projected_next_renewal_date)}</div></div>
            </div>
            <p className="text-xs text-slate-500">Records a renewal of {formatINR(s.subscription_cost)} in the history. No payment is processed.</p>
          </div>
        }
      />

      <Modal open={editing} onClose={() => setEditing(false)} title={`Edit ${s.subscription_name}`} size="lg"
        footer={<><Button variant="secondary" onClick={() => setEditing(false)} disabled={update.isPending}>Cancel</Button><Button type="submit" form="subscription-edit" loading={update.isPending}>Save changes</Button></>}>
        <SubscriptionForm
          id="subscription-edit"
          mode="edit"
          initial={subscriptionToForm(s)}
          onSubmit={async (body) => {
            if (Object.keys(body).length === 0) { setEditing(false); return; }
            const res = await update.mutateAsync(body);
            toast.success(res.message ?? "Subscription updated");
            setEditing(false);
          }}
        />
      </Modal>
    </>
  );
}
