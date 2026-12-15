import clsx from "clsx";
import { CreditCard, Download, Plus, Search, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useSubscriptions } from "../api/hooks";
import { Badge, StatusBadge } from "../components/ui/Badge";
import { Button, LinkButton } from "../components/ui/Button";
import { SelectInput } from "../components/ui/Field";
import { PageHeader, Pagination, UtilizationBar } from "../components/ui/Layout";
import { EmptyState, ErrorState, TableSkeleton } from "../components/ui/States";
import { useDebounced, useUrlFilters } from "../hooks/useUrlFilters";
import { downloadUrl } from "../lib/api";
import { BILLING_CYCLES, SUBSCRIPTION_CATEGORIES, SUBSCRIPTION_STATUSES } from "../lib/constants";
import { formatDate, formatINR, relativeDays } from "../lib/format";

const DEFAULTS = {
  search: "", status: "", billing_cycle: "", category: "", low_utilization: "", renewing_within_days: "",
  sort_by: "next_renewal_date", sort_order: "asc", page: "1",
};

const SORTS = [
  { value: "next_renewal_date:asc", label: "Renewal date (soonest)" },
  { value: "monthly_equivalent_cost:desc", label: "Monthly cost (highest)" },
  { value: "subscription_cost:desc", label: "Cost per cycle (highest)" },
  { value: "license_utilization:asc", label: "Utilization (lowest)" },
  { value: "subscription_name:asc", label: "Name (A–Z)" },
];

export default function Subscriptions() {
  const navigate = useNavigate();
  const { filters, setFilter, setFilters, reset } = useUrlFilters(DEFAULTS);
  const [searchText, setSearchText] = useState(filters.search);
  const debounced = useDebounced(searchText);
  useEffect(() => { if (debounced !== filters.search) setFilter("search", debounced); }, [debounced]); // eslint-disable-line

  const query = useSubscriptions({ ...filters, page_size: 15 });
  const filterKeys = ["search", "status", "billing_cycle", "category", "low_utilization", "renewing_within_days"] as const;
  const filterCount = filterKeys.filter((k) => filters[k] !== "").length;
  const clearAll = () => { reset(); setSearchText(""); };

  return (
    <>
      <PageHeader
        title="Software Subscriptions"
        subtitle="Recurring software, cloud and service spend"
        actions={
          <>
            <a href={downloadUrl("/subscriptions/export", { ...filters, page: undefined })} className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50">
              <Download className="h-4 w-4" /> Export CSV
            </a>
            <LinkButton to="/subscriptions/new" icon={<Plus className="h-4 w-4" />}>Add subscription</LinkButton>
          </>
        }
      />

      <div className="card">
        <div className="space-y-3 border-b border-slate-100 p-4">
          <div className="flex flex-col gap-3 lg:flex-row">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input className="input pl-9" placeholder="Search subscription or provider…" value={searchText} onChange={(e) => setSearchText(e.target.value)} aria-label="Search subscriptions" />
            </div>
            <SelectInput name="sort" aria-label="Sort" className="lg:w-60" value={`${filters.sort_by}:${filters.sort_order}`}
              options={SORTS} onChange={(e) => { const [sort_by, sort_order] = e.target.value.split(":"); setFilters({ sort_by, sort_order }); }} />
          </div>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:flex xl:items-center">
            <SelectInput name="status" aria-label="Status" className="xl:w-40" value={filters.status} placeholder="All statuses" options={SUBSCRIPTION_STATUSES} onChange={(e) => setFilter("status", e.target.value)} />
            <SelectInput name="billing_cycle" aria-label="Billing cycle" className="xl:w-40" value={filters.billing_cycle} placeholder="All cycles" options={BILLING_CYCLES} onChange={(e) => setFilter("billing_cycle", e.target.value)} />
            <SelectInput name="category" aria-label="Category" className="xl:w-52" value={filters.category} placeholder="All categories" options={SUBSCRIPTION_CATEGORIES} onChange={(e) => setFilter("category", e.target.value)} />
            <SelectInput name="renewing_within_days" aria-label="Renewal window" className="xl:w-48" value={filters.renewing_within_days} placeholder="Any renewal date"
              options={[{ value: "7", label: "Renewing ≤ 7 days" }, { value: "30", label: "Renewing ≤ 30 days" }, { value: "90", label: "Renewing ≤ 90 days" }]}
              onChange={(e) => setFilter("renewing_within_days", e.target.value)} />
            <label className="col-span-2 inline-flex items-center gap-2 text-sm text-slate-600 md:col-span-1">
              <input type="checkbox" className="h-4 w-4 rounded border-slate-300 text-brand-600 accent-brand-600" checked={filters.low_utilization === "true"}
                onChange={(e) => setFilter("low_utilization", e.target.checked ? "true" : "")} />
              Low utilization (&lt;50%)
            </label>
            {filterCount > 0 && <Button variant="ghost" size="sm" className="xl:ml-auto" icon={<X className="h-3.5 w-3.5" />} onClick={clearAll}>Clear ({filterCount})</Button>}
          </div>
        </div>

        {query.isLoading ? <TableSkeleton cols={8} /> : query.isError ? (
          <ErrorState error={query.error} onRetry={() => query.refetch()} />
        ) : !query.data?.data.length ? (
          <EmptyState
            icon={<CreditCard className="h-6 w-6" />}
            title={filterCount ? "No subscriptions match these filters" : "No subscriptions yet"}
            message={filterCount ? "Try clearing a filter." : "Add your first subscription to start tracking spend."}
            action={filterCount ? <Button size="sm" variant="secondary" onClick={clearAll}>Clear filters</Button> : <LinkButton to="/subscriptions/new" size="sm">Add subscription</LinkButton>}
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-slate-50/70">
                  <tr>
                    <th className="th">Subscription</th><th className="th">Status</th><th className="th">Category</th>
                    <th className="th text-right">Cost · cycle</th><th className="th text-right">Monthly eq.</th><th className="th">Next renewal</th>
                    <th className="th">License utilization</th>
                  </tr>
                </thead>
                <tbody className={clsx("divide-y divide-slate-100", query.isFetching && "opacity-70")}>
                  {query.data.data.map((s) => (
                    <tr key={s.id} className={clsx("cursor-pointer hover:bg-slate-50", s.low_utilization && s.subscription_status === "Active" && "bg-rose-50/40")} onClick={() => navigate(`/subscriptions/${s.id}`)}>
                      <td className="td"><div className="font-medium text-slate-900">{s.subscription_name}</div><div className="text-xs text-slate-500">{s.service_provider}</div></td>
                      <td className="td"><StatusBadge status={s.subscription_status} /></td>
                      <td className="td">{s.subscription_category}</td>
                      <td className="td text-right"><div className="num font-medium">{formatINR(s.subscription_cost)}</div><div className="text-xs text-slate-500">{s.billing_cycle}</div></td>
                      <td className={clsx("td num text-right", !s.included_in_expenses && "text-slate-400 line-through")}>{formatINR(s.monthly_equivalent_cost)}</td>
                      <td className="td">
                        <div>{formatDate(s.next_renewal_date)}</div>
                        {s.subscription_status === "Active" && (
                          <div className={clsx("text-xs", s.renewal_overdue ? "font-medium text-rose-600" : s.renewal_due_soon ? "font-medium text-amber-700" : "text-slate-500")}>
                            {s.renewal_overdue ? "Overdue · " : ""}{relativeDays(s.days_until_renewal)}
                          </div>
                        )}
                      </td>
                      <td className="td">
                        <div className="flex items-center gap-2">
                          <UtilizationBar pct={s.license_utilization} low={s.low_utilization} />
                          <span className="num text-xs text-slate-500" title={`${s.unused_licenses} unused`}>{s.used_licenses}/{s.total_licenses}</span>
                          {s.low_utilization && <Badge tone="red" dot={false}>Low</Badge>}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination meta={query.data.meta} onPage={(p) => setFilter("page", String(p))} />
          </>
        )}
      </div>
    </>
  );
}
