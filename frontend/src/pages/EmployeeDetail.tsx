import { Laptop, Mail, Pencil } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useEmployee, useEmployeeAssets, useEmployeeHistory } from "../api/hooks";
import { EmployeeFormModal } from "../components/forms/EmployeeFormModal";
import { Badge, StatusBadge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, DetailItem, PageHeader } from "../components/ui/Layout";
import { EmptyState, ErrorState, Spinner } from "../components/ui/States";
import { formatDate, formatDateTime, formatINR } from "../lib/format";

export default function EmployeeDetail() {
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const employee = useEmployee(id);
  const assets = useEmployeeAssets(id);
  const history = useEmployeeHistory(id);
  const [editing, setEditing] = useState(false);

  if (employee.isLoading) return <Spinner />;
  if (employee.isError || !employee.data)
    return <><PageHeader title="Employee" back={{ to: "/employees", label: "Employees" }} /><div className="card"><ErrorState error={employee.error} /></div></>;

  const e = employee.data;
  return (
    <>
      <PageHeader
        back={{ to: "/employees", label: "Employees" }}
        title={<span className="flex items-center gap-3">{e.employee_name} <StatusBadge status={e.employment_status} /></span>}
        subtitle={<span className="inline-flex items-center gap-1.5"><Mail className="h-3.5 w-3.5" />{e.email}</span>}
        actions={<Button variant="secondary" icon={<Pencil className="h-4 w-4" />} onClick={() => setEditing(true)}>Edit employee</Button>}
      />

      {e.employment_status === "Inactive" && e.assigned_asset_count > 0 && (
        <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          This employee is inactive but still holds {e.assigned_asset_count} asset(s). Open each asset to unassign it.
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <Card title="Details">
          <dl className="grid grid-cols-2 gap-4">
            <DetailItem label="Employee ID"><span className="font-mono">{e.employee_id}</span></DetailItem>
            <DetailItem label="Department">{e.department}</DetailItem>
            <DetailItem label="Assets held">{e.assigned_asset_count}</DetailItem>
            <DetailItem label="Added on">{formatDate(e.created_at)}</DetailItem>
          </dl>
        </Card>

        <Card title="Currently assigned assets" className="lg:col-span-2" bodyClass="p-0">
          {assets.isLoading ? <Spinner /> : !assets.data?.length ? (
            <EmptyState icon={<Laptop className="h-6 w-6" />} title="No assets assigned" message="Assign an available asset from its detail page." />
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-slate-50/70"><tr><th className="th">Asset</th><th className="th">Category</th><th className="th text-right">Price</th><th className="th">Warranty</th></tr></thead>
                <tbody className="divide-y divide-slate-100">
                  {assets.data.map((a) => (
                    <tr key={a.id} className="cursor-pointer hover:bg-slate-50" onClick={() => navigate(`/assets/${a.id}`)}>
                      <td className="td"><div className="font-medium text-slate-900">{a.asset_name}</div><div className="text-xs text-slate-500">{a.asset_code}</div></td>
                      <td className="td">{a.asset_category}</td>
                      <td className="td num text-right">{formatINR(a.purchase_price)}</td>
                      <td className="td">{formatDate(a.warranty_expiry_date)} {a.warranty_status === "expiring_soon" && <Badge tone="amber">Soon</Badge>}{a.warranty_status === "expired" && <Badge tone="red">Expired</Badge>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      <Card title="Assignment history" subtitle="Every asset this employee has held" className="mt-4" bodyClass="p-0">
        {history.isLoading ? <Spinner /> : history.isError ? <ErrorState error={history.error} /> : !history.data?.length ? (
          <EmptyState title="No assignment history" />
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full">
              <thead className="bg-slate-50/70"><tr><th className="th">Asset</th><th className="th">Assigned</th><th className="th">Returned</th><th className="th">Notes</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {history.data.map((h) => (
                  <tr key={h.id}>
                    <td className="td"><Link to={`/assets/${h.asset_id}`} className="font-medium text-brand-700 hover:underline">{h.asset_code}</Link> <span className="text-slate-500">· {h.asset_name}</span></td>
                    <td className="td">{formatDateTime(h.assigned_at)}</td>
                    <td className="td">{h.unassigned_at ? formatDateTime(h.unassigned_at) : <Badge tone="indigo">Current</Badge>}</td>
                    <td className="td max-w-xs truncate text-slate-500">{h.notes ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <EmployeeFormModal open={editing} employee={e} onClose={() => setEditing(false)} />
    </>
  );
}
