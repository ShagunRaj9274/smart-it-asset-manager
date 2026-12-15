import { Pencil, Printer, QrCode, Save, UserMinus, UserPlus } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { Link, useParams } from "react-router-dom";
import { useActiveEmployees, useAsset, useAssignAsset, useUnassignAsset, useUpdateAsset } from "../api/hooks";
import { AssetForm, assetToForm } from "../components/forms/AssetForm";
import { Badge, StatusBadge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Field, SelectInput, TextArea, TextInput } from "../components/ui/Field";
import { Card, DetailItem, PageHeader } from "../components/ui/Layout";
import { ConfirmDialog, Modal } from "../components/ui/Modal";
import { EmptyState, ErrorState, Spinner } from "../components/ui/States";
import { ApiError } from "../lib/api";
import { SETTABLE_ASSET_STATUSES } from "../lib/constants";
import { formatDate, formatDateTime, formatINR, relativeDays } from "../lib/format";
import type { AssetDetail as AssetDetailT } from "../types";

function AssignmentPanel({ asset }: { asset: AssetDetailT }) {
  const employees = useActiveEmployees();
  const assign = useAssignAsset(asset.id);
  const unassign = useUnassignAsset(asset.id);
  const [employeeId, setEmployeeId] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string>();
  const [confirm, setConfirm] = useState(false);

  const doAssign = async () => {
    if (!employeeId) return setError("Select an employee to assign this asset to.");
    try {
      const res = await assign.mutateAsync({ employee_id: Number(employeeId), notes: notes.trim() || undefined });
      toast.success(res.message ?? "Asset assigned");
      setEmployeeId(""); setNotes(""); setError(undefined);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not assign asset");
    }
  };

  const doUnassign = async () => {
    try {
      const res = await unassign.mutateAsync({ notes: notes.trim() || undefined });
      toast.success(res.message ?? "Asset unassigned");
      setConfirm(false); setNotes("");
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Could not unassign asset");
      setConfirm(false);
    }
  };

  if (asset.asset_status === "Assigned" && asset.assigned_employee) {
    const emp = asset.assigned_employee;
    return (
      <Card title="Assignment">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-brand-50 text-sm font-semibold text-brand-700">
            {emp.employee_name.split(" ").map((p) => p[0]).slice(0, 2).join("")}
          </div>
          <div className="min-w-0">
            <Link to={`/employees/${emp.id}`} className="font-medium text-slate-900 hover:text-brand-700">{emp.employee_name}</Link>
            <div className="text-xs text-slate-500">{emp.employee_id} · {emp.department}</div>
          </div>
        </div>
        {emp.employment_status === "Inactive" && (
          <p className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800">This employee is inactive — recover and unassign the device.</p>
        )}
        <div className="mt-4">
          <Field label="Return note (optional)" name="return_notes">
            <TextInput name="return_notes" value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g. Returned in good condition" />
          </Field>
        </div>
        <Button variant="secondary" className="mt-3 w-full" icon={<UserMinus className="h-4 w-4" />} onClick={() => setConfirm(true)}>Unassign asset</Button>
        <ConfirmDialog
          open={confirm}
          title="Unassign asset?"
          message={<>{asset.asset_code} will be returned from <b>{emp.employee_name}</b> and its status will change to <b>Available</b>.</>}
          confirmLabel="Unassign"
          tone="danger"
          loading={unassign.isPending}
          onConfirm={doUnassign}
          onCancel={() => setConfirm(false)}
        />
      </Card>
    );
  }

  const blocked = asset.asset_status !== "Available";
  return (
    <Card title="Assignment">
      {blocked ? (
        <p className="text-sm text-slate-500">
          This asset is <b>{asset.asset_status}</b>. Only <b>Available</b> assets can be assigned — change the status first.
        </p>
      ) : (
        <div className="space-y-3">
          <Field label="Assign to active employee" name="assign_employee" error={error} required>
            <SelectInput name="assign_employee" value={employeeId} placeholder={employees.isLoading ? "Loading…" : "Select employee"} invalid={!!error}
              options={(employees.data ?? []).map((e) => ({ value: String(e.id), label: `${e.employee_name} · ${e.department}` }))}
              onChange={(e) => { setEmployeeId(e.target.value); setError(undefined); }} />
          </Field>
          <Field label="Note (optional)" name="assign_notes">
            <TextInput name="assign_notes" value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g. New joiner onboarding" />
          </Field>
          <Button className="w-full" icon={<UserPlus className="h-4 w-4" />} loading={assign.isPending} onClick={doAssign}>Assign asset</Button>
        </div>
      )}
    </Card>
  );
}

function StatusAndNotes({ asset }: { asset: AssetDetailT }) {
  const update = useUpdateAsset(asset.id);
  const [status, setStatus] = useState(asset.asset_status);
  const [notes, setNotes] = useState(asset.notes ?? "");
  const [confirm, setConfirm] = useState(false);
  useEffect(() => { setStatus(asset.asset_status); setNotes(asset.notes ?? ""); }, [asset]);

  const save = async (body: Record<string, unknown>, done?: () => void) => {
    try {
      const res = await update.mutateAsync(body);
      toast.success(res.message ?? "Saved");
      done?.();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Update failed");
      setStatus(asset.asset_status);
    }
  };

  const isAssigned = asset.asset_status === "Assigned";
  return (
    <Card title="Status & notes">
      <Field label="Asset status" name="status_change" hint={isAssigned ? "Unassign the asset before changing its status." : "Assigned is set automatically when you assign the asset."}>
        <div className="flex gap-2">
          <SelectInput name="status_change" value={status} disabled={isAssigned}
            options={isAssigned ? ["Assigned"] : SETTABLE_ASSET_STATUSES}
            onChange={(e) => setStatus(e.target.value as typeof status)} />
          <Button variant="secondary" disabled={isAssigned || status === asset.asset_status} onClick={() => setConfirm(true)}>Apply</Button>
        </div>
      </Field>
      <div className="mt-4">
        <Field label="Additional notes" name="notes_inline">
          <TextArea name="notes_inline" value={notes} onChange={(e) => setNotes(e.target.value)} maxLength={2000} />
        </Field>
        <Button size="sm" className="mt-2" icon={<Save className="h-3.5 w-3.5" />} disabled={notes === (asset.notes ?? "")} loading={update.isPending}
          onClick={() => save({ notes: notes.trim() || null })}>Save notes</Button>
      </div>
      <ConfirmDialog
        open={confirm}
        title="Change asset status?"
        message={<>Change <b>{asset.asset_code}</b> from <b>{asset.asset_status}</b> to <b>{status}</b>?{status === "Retired" && " Retired assets can no longer be assigned."}</>}
        confirmLabel="Change status"
        loading={update.isPending}
        onConfirm={() => save({ asset_status: status }, () => setConfirm(false))}
        onCancel={() => { setConfirm(false); setStatus(asset.asset_status); }}
      />
    </Card>
  );
}

export default function AssetDetail() {
  const id = Number(useParams().id);
  const query = useAsset(id);
  const update = useUpdateAsset(id);
  const [editing, setEditing] = useState(false);
  const [showQr, setShowQr] = useState(false);

  if (query.isLoading) return <Spinner label="Loading asset…" />;
  if (query.isError || !query.data)
    return <><PageHeader title="Asset" back={{ to: "/assets", label: "IT Assets" }} /><div className="card"><ErrorState error={query.error} onRetry={() => query.refetch()} /></div></>;

  const a = query.data;
  const assetUrl = `${window.location.origin}/assets/${a.id}`;

  return (
    <>
      <PageHeader
        back={{ to: "/assets", label: "IT Assets" }}
        title={<span className="flex flex-wrap items-center gap-3">{a.asset_name} <StatusBadge status={a.asset_status} /></span>}
        subtitle={<><span className="font-mono">{a.asset_code}</span> · {a.asset_category} · {a.brand} {a.model}</>}
        actions={
          <>
            <Button variant="secondary" icon={<QrCode className="h-4 w-4" />} onClick={() => setShowQr(true)}>QR label</Button>
            <Button icon={<Pencil className="h-4 w-4" />} onClick={() => setEditing(true)}>Edit details</Button>
          </>
        }
      />

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <Card title="Asset information">
            <dl className="grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-3">
              <DetailItem label="Asset ID"><span className="font-mono">{a.asset_code}</span></DetailItem>
              <DetailItem label="Category">{a.asset_category}</DetailItem>
              <DetailItem label="Serial number"><span className="font-mono">{a.serial_number}</span></DetailItem>
              <DetailItem label="Brand">{a.brand}</DetailItem>
              <DetailItem label="Model">{a.model}</DetailItem>
              <DetailItem label="Purchase price"><span className="num font-semibold">{formatINR(a.purchase_price)}</span></DetailItem>
              <DetailItem label="Purchase date">{formatDate(a.purchase_date)}</DetailItem>
              <DetailItem label="Warranty expiry">
                <div>{formatDate(a.warranty_expiry_date)}</div>
                <div className="mt-1">
                  {a.warranty_status === "expired" ? <Badge tone="slate">Expired {relativeDays(a.days_to_warranty_expiry)}</Badge>
                    : a.warranty_status === "expiring_soon" ? <Badge tone="amber">Expires {relativeDays(a.days_to_warranty_expiry)}</Badge>
                    : <Badge tone="green">Covered · {relativeDays(a.days_to_warranty_expiry)}</Badge>}
                </div>
              </DetailItem>
              <DetailItem label="Last updated">{formatDateTime(a.updated_at)}</DetailItem>
            </dl>
            {a.notes && (
              <div className="mt-5 rounded-lg bg-slate-50 px-4 py-3 text-sm text-slate-600">
                <div className="mb-1 text-xs font-medium tracking-wide text-slate-500 uppercase">Notes</div>{a.notes}
              </div>
            )}
          </Card>

          <Card title="Assignment history" subtitle="Audit trail of everyone who has held this asset" bodyClass="p-0">
            {!a.assignment_history.length ? <EmptyState title="Never assigned" message="History appears here once the asset is assigned." /> : (
              <ol className="divide-y divide-slate-100">
                {a.assignment_history.map((h) => (
                  <li key={h.id} className="flex items-start gap-3 px-5 py-3.5">
                    <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${h.unassigned_at ? "bg-slate-300" : "bg-brand-500"}`} />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link to={`/employees/${h.employee.id}`} className="text-sm font-medium text-slate-900 hover:text-brand-700">{h.employee.employee_name}</Link>
                        {!h.unassigned_at && <Badge tone="indigo">Current</Badge>}
                      </div>
                      <p className="text-xs text-slate-500">
                        {formatDateTime(h.assigned_at)} → {h.unassigned_at ? formatDateTime(h.unassigned_at) : "present"}
                      </p>
                      {h.notes && <p className="mt-0.5 text-xs text-slate-500 italic">{h.notes}</p>}
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </Card>
        </div>

        <div className="space-y-4">
          <AssignmentPanel asset={a} />
          <StatusAndNotes asset={a} />
        </div>
      </div>

      <Modal
        open={editing}
        onClose={() => setEditing(false)}
        title={`Edit ${a.asset_code}`}
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => setEditing(false)} disabled={update.isPending}>Cancel</Button>
            <Button type="submit" form="asset-edit" loading={update.isPending}>Save changes</Button>
          </>
        }
      >
        <AssetForm
          id="asset-edit"
          mode="edit"
          initial={assetToForm(a)}
          onSubmit={async (body) => {
            if (Object.keys(body).length === 0) { setEditing(false); return; }
            const res = await update.mutateAsync(body);
            toast.success(res.message ?? "Asset updated");
            setEditing(false);
          }}
        />
      </Modal>

      <Modal open={showQr} onClose={() => setShowQr(false)} title="Asset QR label" description="Stick this on the device; scanning opens this page."
        footer={<Button icon={<Printer className="h-4 w-4" />} onClick={() => window.print()}>Print</Button>}>
        <div className="flex flex-col items-center gap-3 py-2">
          <div className="rounded-xl border border-slate-200 p-4"><QRCodeSVG value={assetUrl} size={180} level="M" /></div>
          <div className="text-center">
            <div className="font-mono text-lg font-semibold text-slate-900">{a.asset_code}</div>
            <div className="text-sm text-slate-500">{a.asset_name} · S/N {a.serial_number}</div>
          </div>
        </div>
      </Modal>
    </>
  );
}
