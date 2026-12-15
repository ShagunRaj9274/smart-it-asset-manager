import clsx from "clsx";
import {
  AlertTriangle, ArrowRight, BadgeIndianRupee, Boxes, CalendarClock, CheckCircle2, CircleSlash, CreditCard,
  IndianRupee, Lightbulb, PackageCheck, Pencil, Plus, ShieldAlert, UserCheck, Wrench,
} from "lucide-react";
import { useState, type ReactNode } from "react";
import toast from "react-hot-toast";
import { Link, useNavigate } from "react-router-dom";
import {
  useAssetDistribution, useDashboardSummary, useExpenses, useLicenseUtilization, useRecommendations,
  useSetBudget, useUpcomingRenewals, useWarrantyExpiring,
} from "../api/hooks";
import { CountBars, MoneyBars, StatusSegments, UtilizationBars } from "../components/charts/Charts";
import { Badge, StatusBadge } from "../components/ui/Badge";
import { Button, LinkButton } from "../components/ui/Button";
import { Field, TextInput } from "../components/ui/Field";
import { Card, PageHeader } from "../components/ui/Layout";
import { Modal } from "../components/ui/Modal";
import { EmptyState, ErrorState, Skeleton } from "../components/ui/States";
import { ApiError } from "../lib/api";
import { formatDate, formatINR, formatINRShort, formatNumber, relativeDays } from "../lib/format";

type Tone = "indigo" | "green" | "amber" | "rose" | "sky" | "violet" | "slate";
const ICON_TONES: Record<Tone, string> = {
  indigo: "bg-brand-50 text-brand-600",
  green: "bg-emerald-50 text-emerald-600",
  amber: "bg-amber-50 text-amber-600",
  rose: "bg-rose-50 text-rose-600",
  sky: "bg-sky-50 text-sky-600",
  violet: "bg-violet-50 text-violet-600",
  slate: "bg-slate-100 text-slate-500",
};

function StatCard({ label, value, hint, icon, tone = "indigo", to }: {
  label: string; value: ReactNode; hint?: ReactNode; icon: ReactNode; tone?: Tone; to?: string;
}) {
  const body = (
    <div className="flex items-start justify-between gap-3">
      <div className="min-w-0">
        <p className="text-[13px] font-medium text-slate-500">{label}</p>
        <p className="num mt-1.5 text-xl font-semibold tracking-tight whitespace-nowrap text-slate-900 sm:text-2xl">{value}</p>
        {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
      </div>
      <div className={clsx("hidden h-9 w-9 shrink-0 items-center justify-center rounded-lg sm:flex", ICON_TONES[tone])}>{icon}</div>
    </div>
  );
  return to ? (
    <Link to={to} className="card block p-4 transition hover:border-brand-200 hover:shadow-md">{body}</Link>
  ) : (
    <div className="card p-4">{body}</div>
  );
}

function SectionLabel({ children }: { children: ReactNode }) {
  return <h2 className="mb-3 text-xs font-semibold tracking-wider text-slate-500 uppercase">{children}</h2>;
}

function BudgetCard() {
  const { data } = useDashboardSummary();
  const setBudget = useSetBudget();
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState("");
  const [error, setError] = useState<string>();
  if (!data) return null;
  const b = data.budget;
  const pct = b.utilization_pct ?? 0;

  const save = async (clear = false) => {
    if (!clear && (!value || Number(value) <= 0)) return setError("Enter an amount greater than zero.");
    try {
      const res = await setBudget.mutateAsync(clear ? null : value);
      toast.success(res.message ?? "Budget saved");
      setOpen(false);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save budget");
    }
  };

  return (
    <Card
      title="Monthly budget vs. expense"
      subtitle="Recurring subscription spend against your configured technology budget"
      actions={
        <Button variant="ghost" size="sm" icon={<Pencil className="h-3.5 w-3.5" />}
          onClick={() => { setValue(b.monthly_budget ? String(b.monthly_budget) : ""); setError(undefined); setOpen(true); }}>
          {b.monthly_budget ? "Edit" : "Set budget"}
        </Button>
      }
    >
      {b.monthly_budget == null ? (
        <p className="text-sm text-slate-500">No budget configured. Set one to track spend against it.</p>
      ) : (
        <>
          <div className="flex flex-wrap items-end justify-between gap-2">
            <div>
              <span className="num text-2xl font-semibold text-slate-900">{formatINRShort(b.monthly_expense)}</span>
              <span className="text-sm text-slate-500"> of {formatINRShort(b.monthly_budget)}</span>
            </div>
            {b.over_budget ? (
              <Badge tone="red">Over budget by {formatINRShort(Math.abs(b.remaining ?? 0))}</Badge>
            ) : (
              <Badge tone="green">{formatINRShort(b.remaining)} headroom</Badge>
            )}
          </div>
          <div className="mt-3 h-2.5 overflow-hidden rounded-full bg-slate-100">
            <div
              className={clsx("h-full rounded-full transition-all", b.over_budget ? "bg-rose-500" : pct > 85 ? "bg-amber-500" : "bg-emerald-500")}
              style={{ width: `${Math.min(pct, 100)}%` }}
            />
          </div>
          <p className="mt-2 text-xs text-slate-500">{pct.toFixed(1)}% of monthly budget used</p>
        </>
      )}
      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Monthly technology budget"
        description="Used for the budget vs. expense comparison (INR / month)."
        footer={
          <>
            {b.monthly_budget != null && <Button variant="ghost" onClick={() => save(true)} disabled={setBudget.isPending}>Clear budget</Button>}
            <Button variant="secondary" onClick={() => setOpen(false)}>Cancel</Button>
            <Button onClick={() => save()} loading={setBudget.isPending}>Save</Button>
          </>
        }
      >
        <Field label="Budget per month (₹)" name="monthly_budget" error={error} required>
          <TextInput name="monthly_budget" type="number" min="1" step="0.01" value={value} invalid={!!error}
            onChange={(e) => { setValue(e.target.value); setError(undefined); }} />
        </Field>
      </Modal>
    </Card>
  );
}

const SEVERITY_STYLE = {
  high: { tone: "red" as const, icon: <ShieldAlert className="h-4 w-4 text-rose-500" /> },
  medium: { tone: "amber" as const, icon: <AlertTriangle className="h-4 w-4 text-amber-500" /> },
  low: { tone: "sky" as const, icon: <Lightbulb className="h-4 w-4 text-sky-500" /> },
};

function Recommendations() {
  const { data, isLoading } = useRecommendations();
  const totalSaving = (data ?? []).reduce((s, r) => s + (r.estimated_monthly_saving ?? 0), 0);
  return (
    <Card
      title="Optimisation & action items"
      subtitle={totalSaving > 0 ? `Up to ${formatINRShort(totalSaving)}/month in estimated unused-license spend` : "Rule-based checks over live data"}
      bodyClass="p-0"
    >
      {isLoading ? (
        <div className="space-y-3 p-5">{[1, 2, 3].map((i) => <Skeleton key={i} className="h-12 w-full" />)}</div>
      ) : !data?.length ? (
        <EmptyState icon={<CheckCircle2 className="h-6 w-6 text-emerald-500" />} title="All clear" message="No recommendations right now." />
      ) : (
        <ul className="max-h-[340px] divide-y divide-slate-100 overflow-y-auto">
          {data.map((r, i) => (
            <li key={i}>
              <Link to={`/${r.entity_type === "asset" ? "assets" : "subscriptions"}/${r.entity_id}`} className="flex gap-3 px-5 py-3.5 hover:bg-slate-50">
                <div className="mt-0.5">{SEVERITY_STYLE[r.severity].icon}</div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-medium text-slate-900">{r.title}</p>
                    {r.estimated_monthly_saving ? <Badge tone="green" dot={false}>~{formatINRShort(r.estimated_monthly_saving)}/mo</Badge> : null}
                  </div>
                  <p className="mt-0.5 text-xs leading-relaxed text-slate-500">{r.description}</p>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

export default function Dashboard() {
  const navigate = useNavigate();
  const summary = useDashboardSummary();
  const expenses = useExpenses();
  const renewals = useUpcomingRenewals();
  const warranty = useWarrantyExpiring();
  const distribution = useAssetDistribution();
  const licenses = useLicenseUtilization();

  if (summary.isError) {
    return (
      <>
        <PageHeader title="Technology Dashboard" />
        <div className="card"><ErrorState error={summary.error} onRetry={() => summary.refetch()} /></div>
      </>
    );
  }

  const s = summary.data;
  const loadingCards = !s;

  return (
    <>
      <PageHeader
        title="Technology Dashboard"
        subtitle={s ? `Live overview · as of ${formatDate(s.as_of)} (IST) · alerts look ${s.alert_window_days} days ahead` : "Live overview of assets, subscriptions and spend"}
        actions={
          <>
            <LinkButton to="/subscriptions/new" variant="secondary" icon={<Plus className="h-4 w-4" />}>Subscription</LinkButton>
            <LinkButton to="/assets/new" icon={<Plus className="h-4 w-4" />}>Register asset</LinkButton>
          </>
        }
      />

      {/* ---------------- KPI cards ---------------- */}
      <SectionLabel>IT assets</SectionLabel>
      <div className="mb-6 grid grid-cols-2 gap-3 md:grid-cols-3 2xl:grid-cols-6">
        {loadingCards ? (
          Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-[104px] rounded-xl" />)
        ) : (
          <>
            <StatCard label="Total IT assets" value={formatNumber(s.assets.total)} hint={`${s.assets.retired} retired`} icon={<Boxes className="h-[18px] w-[18px]" />} to="/assets" />
            <StatCard label="Assigned" value={s.assets.assigned} icon={<UserCheck className="h-[18px] w-[18px]" />} tone="indigo" to="/assets?status=Assigned" />
            <StatCard label="Available" value={s.assets.available} icon={<PackageCheck className="h-[18px] w-[18px]" />} tone="green" to="/assets?status=Available" />
            <StatCard label="Under maintenance" value={s.assets.under_maintenance} icon={<Wrench className="h-[18px] w-[18px]" />} tone="amber" to="/assets?status=Under+Maintenance" />
            <StatCard label="Total purchase value" value={formatINRShort(s.assets.total_purchase_value)} icon={<BadgeIndianRupee className="h-[18px] w-[18px]" />} tone="violet" />
            <StatCard label="Warranty expiring ≤30d" value={s.assets.warranty_expiring_soon} hint="Non-retired assets" icon={<ShieldAlert className="h-[18px] w-[18px]" />} tone={s.assets.warranty_expiring_soon ? "rose" : "slate"} />
          </>
        )}
      </div>

      <SectionLabel>Subscriptions & licenses</SectionLabel>
      <div className="mb-6 grid grid-cols-2 gap-3 md:grid-cols-3 2xl:grid-cols-6">
        {loadingCards ? (
          Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-[104px] rounded-xl" />)
        ) : (
          <>
            <StatCard label="Active subscriptions" value={s.subscriptions.active} hint={`of ${s.subscriptions.total} total`} icon={<CreditCard className="h-[18px] w-[18px]" />} tone="sky" to="/subscriptions?status=Active" />
            <StatCard label="Est. monthly expense" value={formatINRShort(s.subscriptions.monthly_expense)} hint="Active subscriptions only" icon={<IndianRupee className="h-[18px] w-[18px]" />} tone="indigo" />
            <StatCard label="Est. annual expense" value={formatINRShort(s.subscriptions.annual_expense)} hint="Annualised run-rate" icon={<IndianRupee className="h-[18px] w-[18px]" />} tone="violet" />
            <StatCard label="Renewing ≤30 days" value={s.subscriptions.renewing_soon}
              hint={s.subscriptions.overdue_renewals ? `${s.subscriptions.overdue_renewals} overdue` : "None overdue"}
              icon={<CalendarClock className="h-[18px] w-[18px]" />} tone={s.subscriptions.renewing_soon ? "amber" : "slate"} to="/subscriptions?renewing_within_days=30" />
            <StatCard label="Unused licenses" value={formatNumber(s.licenses.total_unused)} hint={`${s.licenses.overall_utilization}% overall utilization`} icon={<CircleSlash className="h-[18px] w-[18px]" />} tone="slate" to="/subscriptions?low_utilization=true" />
            <StatCard label="Est. unused license cost" value={formatINRShort(s.licenses.unused_monthly_cost)} hint="Per month (allocation)" icon={<AlertTriangle className="h-[18px] w-[18px]" />} tone="rose" />
          </>
        )}
      </div>

      {/* ---------------- Charts ---------------- */}
      <div className="mb-6 grid gap-4 xl:grid-cols-2">
        <Card title="Monthly equivalent spend by category" subtitle={expenses.data ? `Total ${formatINR(expenses.data.totals.monthly_equivalent)} / month` : undefined}>
          {expenses.isLoading ? <Skeleton className="h-60 w-full" /> : expenses.data?.by_category.length ? (
            <MoneyBars data={expenses.data.by_category.map((g) => ({ name: g.name, value: g.monthly_equivalent, count: g.subscription_count, share: g.share_pct }))} />
          ) : <EmptyState title="No active subscriptions" message="Spend appears once active subscriptions exist." />}
        </Card>
        <Card title="Monthly equivalent spend by service provider" subtitle="Where the money goes">
          {expenses.isLoading ? <Skeleton className="h-60 w-full" /> : expenses.data?.by_provider.length ? (
            <MoneyBars data={expenses.data.by_provider.map((g) => ({ name: g.name, value: g.monthly_equivalent, count: g.subscription_count, share: g.share_pct }))} />
          ) : <EmptyState title="No active subscriptions" />}
        </Card>
      </div>

      <div className="mb-6 grid gap-4 xl:grid-cols-5">
        <Card title="IT assets by category" subtitle="Count of assets; hover for purchase value" className="xl:col-span-3">
          {distribution.isLoading ? <Skeleton className="h-60 w-full" /> : distribution.data?.by_category.length ? (
            <CountBars data={distribution.data.by_category} height={260} />
          ) : <EmptyState title="No assets yet" action={<LinkButton to="/assets/new" size="sm">Register asset</LinkButton>} />}
        </Card>
        <div className="space-y-4 xl:col-span-2">
          <Card title="IT assets by status">
            {distribution.isLoading ? <Skeleton className="h-24 w-full" /> : distribution.data?.by_status.length ? (
              <StatusSegments data={distribution.data.by_status} />
            ) : <EmptyState title="No assets yet" />}
          </Card>
          <BudgetCard />
        </div>
      </div>

      <div className="mb-6 grid gap-4 xl:grid-cols-5">
        <Card title="Software license utilization" subtitle="Active subscriptions · bars in red are below 50% utilization" className="xl:col-span-3">
          {licenses.isLoading ? <Skeleton className="h-60 w-full" /> : licenses.data?.length ? (
            <UtilizationBars data={licenses.data.map((l) => ({ name: l.subscription_name, pct: l.utilization_pct, low: l.low_utilization, used: l.used_licenses, total: l.total_licenses }))} />
          ) : <EmptyState title="No active subscriptions" />}
        </Card>
        <div className="xl:col-span-2"><Recommendations /></div>
      </div>

      {/* ---------------- Alert tables ---------------- */}
      <div className="grid gap-4 xl:grid-cols-2">
        <Card title="Upcoming renewals" subtitle="Active subscriptions renewing in the next 30 days" bodyClass="p-0"
          actions={<Link to="/subscriptions?renewing_within_days=30" className="inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:text-brand-700">View all <ArrowRight className="h-3.5 w-3.5" /></Link>}>
          {renewals.isLoading ? <div className="p-5"><Skeleton className="h-32 w-full" /></div> : renewals.isError ? <ErrorState error={renewals.error} /> : !renewals.data?.length ? (
            <EmptyState icon={<CalendarClock className="h-6 w-6" />} title="No renewals in the next 30 days" />
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-slate-50/70"><tr><th className="th">Subscription</th><th className="th">Renews</th><th className="th text-right">Cost</th><th className="th">Auto</th></tr></thead>
                <tbody className="divide-y divide-slate-100">
                  {renewals.data.map((r) => (
                    <tr key={r.id} className="cursor-pointer hover:bg-slate-50" onClick={() => navigate(`/subscriptions/${r.id}`)}>
                      <td className="td"><div className="font-medium text-slate-900">{r.subscription_name}</div><div className="text-xs text-slate-500">{r.service_provider} · {r.billing_cycle}</div></td>
                      <td className="td"><div>{formatDate(r.next_renewal_date)}</div><div className={clsx("text-xs", r.days_until_renewal <= 7 ? "font-medium text-rose-600" : "text-slate-500")}>{relativeDays(r.days_until_renewal)}</div></td>
                      <td className="td num text-right font-medium">{formatINR(r.subscription_cost)}</td>
                      <td className="td">{r.auto_renewal ? <Badge tone="green">On</Badge> : <Badge tone="amber">Off</Badge>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        <Card title="Warranty expiring soon" subtitle="Non-retired assets whose warranty ends in the next 30 days" bodyClass="p-0">
          {warranty.isLoading ? <div className="p-5"><Skeleton className="h-32 w-full" /></div> : warranty.isError ? <ErrorState error={warranty.error} /> : !warranty.data?.length ? (
            <EmptyState icon={<ShieldAlert className="h-6 w-6" />} title="No warranties expiring in the next 30 days" />
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-slate-50/70"><tr><th className="th">Asset</th><th className="th">Assigned to</th><th className="th">Expires</th></tr></thead>
                <tbody className="divide-y divide-slate-100">
                  {warranty.data.map((w) => (
                    <tr key={w.id} className="cursor-pointer hover:bg-slate-50" onClick={() => navigate(`/assets/${w.id}`)}>
                      <td className="td"><div className="font-medium text-slate-900">{w.asset_name}</div><div className="mt-0.5 flex items-center gap-2 text-xs text-slate-500">{w.asset_code} <StatusBadge status={w.asset_status} /></div></td>
                      <td className="td">{w.assigned_employee_name ?? <span className="text-slate-400">—</span>}</td>
                      <td className="td"><div>{formatDate(w.warranty_expiry_date)}</div><div className={clsx("text-xs", w.days_remaining <= 7 ? "font-medium text-rose-600" : "text-slate-500")}>{relativeDays(w.days_remaining)}</div></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>
    </>
  );
}
