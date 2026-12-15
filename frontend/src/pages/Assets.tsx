import clsx from "clsx";
import { ArrowDown, ArrowUp, ArrowUpDown, Boxes, Download, Plus, Search, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAllEmployees, useAssets } from "../api/hooks";
import { Badge, StatusBadge } from "../components/ui/Badge";
import { Button, LinkButton } from "../components/ui/Button";
import { SelectInput } from "../components/ui/Field";
import { PageHeader, Pagination } from "../components/ui/Layout";
import { EmptyState, ErrorState, TableSkeleton } from "../components/ui/States";
import { useDebounced, useUrlFilters } from "../hooks/useUrlFilters";
import { downloadUrl } from "../lib/api";
import { ASSET_CATEGORIES, ASSET_STATUSES } from "../lib/constants";
import { formatDate, formatINR } from "../lib/format";

const DEFAULTS = {
  search: "", category: "", status: "", assigned_employee_id: "",
  sort_by: "created_at", sort_order: "desc", page: "1",
};

function SortHeader({ label, field, filters, setFilters, className }: {
  label: string; field: string; filters: typeof DEFAULTS; setFilters: (c: Partial<typeof DEFAULTS>) => void; className?: string;
}) {
  const active = filters.sort_by === field;
  const Icon = !active ? ArrowUpDown : filters.sort_order === "asc" ? ArrowUp : ArrowDown;
  return (
    <th className={clsx("th", className)}>
      <button
        className={clsx("inline-flex items-center gap-1 uppercase hover:text-slate-800", active && "text-brand-700")}
        onClick={() => {
          if (active) setFilters({ sort_order: filters.sort_order === "asc" ? "desc" : "asc" });
          else setFilters({ sort_by: field, sort_order: "desc" });
        }}
      >
        {label} <Icon className="h-3.5 w-3.5" />
      </button>
    </th>
  );
}

export default function Assets() {
  const navigate = useNavigate();
  const { filters, setFilter, setFilters, reset, activeCount } = useUrlFilters(DEFAULTS);
  const [searchText, setSearchText] = useState(filters.search);
  const debounced = useDebounced(searchText);
  useEffect(() => { if (debounced !== filters.search) setFilter("search", debounced); }, [debounced]); // eslint-disable-line

  const query = useAssets({ ...filters, page_size: 15 });
  const employees = useAllEmployees();
  const exportParams = { ...filters, page: undefined };
  const filterCount = activeCount - (filters.sort_by !== DEFAULTS.sort_by || filters.sort_order !== DEFAULTS.sort_order ? 1 : 0);

  const clearAll = () => { reset(); setSearchText(""); };

  return (
    <>
      <PageHeader
        title="IT Assets"
        subtitle="Centralised inventory of company-owned devices"
        actions={
          <>
            <a href={downloadUrl("/assets/export", exportParams)} className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50">
              <Download className="h-4 w-4" /> Export CSV
            </a>
            <LinkButton to="/assets/new" icon={<Plus className="h-4 w-4" />}>Register asset</LinkButton>
          </>
        }
      />

      <div className="card">
        <div className="flex flex-col gap-3 border-b border-slate-100 p-4 xl:flex-row xl:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input className="input pl-9" placeholder="Search by asset name, Asset ID or serial number…" value={searchText} onChange={(e) => setSearchText(e.target.value)} aria-label="Search assets" />
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 xl:flex">
            <SelectInput name="category" aria-label="Category" className="xl:w-48" value={filters.category} placeholder="All categories" options={ASSET_CATEGORIES} onChange={(e) => setFilter("category", e.target.value)} />
            <SelectInput name="status" aria-label="Status" className="xl:w-44" value={filters.status} placeholder="All statuses" options={ASSET_STATUSES} onChange={(e) => setFilter("status", e.target.value)} />
            <SelectInput name="assigned_employee_id" aria-label="Assigned employee" className="xl:w-52" value={filters.assigned_employee_id} placeholder="Any employee"
              options={(employees.data ?? []).map((e) => ({ value: String(e.id), label: e.employee_name }))} onChange={(e) => setFilter("assigned_employee_id", e.target.value)} />
          </div>
          {filterCount > 0 && <Button variant="ghost" size="sm" icon={<X className="h-3.5 w-3.5" />} onClick={clearAll}>Clear ({filterCount})</Button>}
        </div>

        {query.isLoading ? <TableSkeleton cols={7} /> : query.isError ? (
          <ErrorState error={query.error} onRetry={() => query.refetch()} />
        ) : !query.data?.data.length ? (
          <EmptyState
            icon={<Boxes className="h-6 w-6" />}
            title={filterCount ? "No assets match these filters" : "No assets registered yet"}
            message={filterCount ? "Try removing a filter or changing your search." : "Register your first device to build the inventory."}
            action={filterCount ? <Button size="sm" variant="secondary" onClick={clearAll}>Clear filters</Button> : <LinkButton to="/assets/new" size="sm">Register asset</LinkButton>}
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-slate-50/70">
                  <tr>
                    <th className="th">Asset ID</th>
                    <th className="th">Asset name</th>
                    <th className="th">Status</th>
                    <th className="th">Category · Brand</th>
                    <SortHeader label="Price" field="purchase_price" filters={filters} setFilters={setFilters} className="text-right" />
                    <SortHeader label="Purchased" field="purchase_date" filters={filters} setFilters={setFilters} />
                    <th className="th">Assigned to</th>
                    <th className="th">Warranty expiry</th>
                  </tr>
                </thead>
                <tbody className={clsx("divide-y divide-slate-100", query.isFetching && "opacity-70")}>
                  {query.data.data.map((a) => (
                    <tr key={a.id} className="cursor-pointer hover:bg-slate-50" onClick={() => navigate(`/assets/${a.id}`)}>
                      <td className="td font-mono text-xs font-medium text-slate-900">{a.asset_code}</td>
                      <td className="td"><div className="font-medium text-slate-900">{a.asset_name}</div><div className="font-mono text-xs text-slate-400">{a.serial_number}</div></td>
                      <td className="td"><StatusBadge status={a.asset_status} /></td>
                      <td className="td"><div>{a.asset_category}</div><div className="text-xs text-slate-500">{a.brand}</div></td>
                      <td className="td num text-right font-medium">{formatINR(a.purchase_price)}</td>
                      <td className="td">{formatDate(a.purchase_date)}</td>
                      <td className="td">{a.assigned_employee ? a.assigned_employee.employee_name : <span className="text-slate-400">—</span>}</td>
                      <td className="td">
                        <div>{formatDate(a.warranty_expiry_date)}</div>
                        <div className="mt-0.5">
                          {a.warranty_status === "expiring_soon" && a.asset_status !== "Retired" && <Badge tone="amber" dot={false}>{a.days_to_warranty_expiry}d left</Badge>}
                          {a.warranty_status === "expired" && <Badge tone="slate" dot={false}>Expired</Badge>}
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
