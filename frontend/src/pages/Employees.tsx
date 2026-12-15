import { Pencil, Plus, Search, Users, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useDepartments, useEmployees } from "../api/hooks";
import { EmployeeFormModal } from "../components/forms/EmployeeFormModal";
import { StatusBadge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { SelectInput } from "../components/ui/Field";
import { PageHeader, Pagination } from "../components/ui/Layout";
import { EmptyState, ErrorState, TableSkeleton } from "../components/ui/States";
import { useDebounced, useUrlFilters } from "../hooks/useUrlFilters";
import { EMPLOYMENT_STATUSES } from "../lib/constants";
import type { Employee } from "../types";

const DEFAULTS = { department: "", status: "", search: "", page: "1" };

export default function Employees() {
  const navigate = useNavigate();
  const { filters, setFilter, reset, activeCount } = useUrlFilters(DEFAULTS);
  const [searchText, setSearchText] = useState(filters.search);
  const debounced = useDebounced(searchText);
  useEffect(() => { if (debounced !== filters.search) setFilter("search", debounced); }, [debounced]); // eslint-disable-line

  const query = useEmployees({ ...filters, page_size: 15 });
  const departments = useDepartments();
  const [modal, setModal] = useState<{ open: boolean; employee: Employee | null }>({ open: false, employee: null });

  return (
    <>
      <PageHeader
        title="Employees"
        subtitle="People who can be assigned company IT assets"
        actions={<Button icon={<Plus className="h-4 w-4" />} onClick={() => setModal({ open: true, employee: null })}>Add employee</Button>}
      />

      <div className="card">
        <div className="flex flex-col gap-3 border-b border-slate-100 p-4 lg:flex-row lg:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input className="input pl-9" placeholder="Search name, Employee ID or email…" value={searchText} onChange={(e) => setSearchText(e.target.value)} aria-label="Search employees" />
          </div>
          <div className="grid grid-cols-2 gap-3 lg:flex">
            <SelectInput name="department" aria-label="Department" className="lg:w-48" value={filters.department} placeholder="All departments"
              options={departments.data ?? []} onChange={(e) => setFilter("department", e.target.value)} />
            <SelectInput name="status" aria-label="Status" className="lg:w-40" value={filters.status} placeholder="All statuses"
              options={EMPLOYMENT_STATUSES} onChange={(e) => setFilter("status", e.target.value)} />
          </div>
          {activeCount > 0 && (
            <Button variant="ghost" size="sm" icon={<X className="h-3.5 w-3.5" />} onClick={() => { reset(); setSearchText(""); }}>Clear</Button>
          )}
        </div>

        {query.isLoading ? <TableSkeleton cols={5} /> : query.isError ? (
          <ErrorState error={query.error} onRetry={() => query.refetch()} />
        ) : !query.data?.data.length ? (
          <EmptyState
            icon={<Users className="h-6 w-6" />}
            title={activeCount ? "No employees match your filters" : "No employees yet"}
            message={activeCount ? "Try a different department, status or search term." : "Add your first employee to start assigning assets."}
            action={activeCount ? <Button variant="secondary" size="sm" onClick={() => { reset(); setSearchText(""); }}>Clear filters</Button>
              : <Button size="sm" onClick={() => setModal({ open: true, employee: null })}>Add employee</Button>}
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-slate-50/70">
                  <tr>
                    <th className="th">Employee</th><th className="th">Employee ID</th><th className="th">Department</th>
                    <th className="th">Status</th><th className="th text-center">Assets</th><th className="th"><span className="sr-only">Actions</span></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {query.data.data.map((e) => (
                    <tr key={e.id} className="cursor-pointer hover:bg-slate-50" onClick={() => navigate(`/employees/${e.id}`)}>
                      <td className="td">
                        <div className="flex items-center gap-3">
                          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-50 text-xs font-semibold text-brand-700">
                            {e.employee_name.split(" ").map((p) => p[0]).slice(0, 2).join("")}
                          </div>
                          <div><div className="font-medium text-slate-900">{e.employee_name}</div><div className="text-xs text-slate-500">{e.email}</div></div>
                        </div>
                      </td>
                      <td className="td font-mono text-xs">{e.employee_id}</td>
                      <td className="td">{e.department}</td>
                      <td className="td"><StatusBadge status={e.employment_status} /></td>
                      <td className="td num text-center">{e.assigned_asset_count}</td>
                      <td className="td text-right">
                        <Button variant="ghost" size="sm" icon={<Pencil className="h-3.5 w-3.5" />}
                          onClick={(ev) => { ev.stopPropagation(); setModal({ open: true, employee: e }); }}>Edit</Button>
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

      <EmployeeFormModal open={modal.open} employee={modal.employee} onClose={() => setModal({ open: false, employee: null })} />
    </>
  );
}
