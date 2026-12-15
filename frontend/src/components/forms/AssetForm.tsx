import { useState, type ReactNode } from "react";
import { useActiveEmployees } from "../../api/hooks";
import { ApiError } from "../../lib/api";
import { ASSET_CATEGORIES, SETTABLE_ASSET_STATUSES } from "../../lib/constants";
import { todayIST } from "../../lib/format";
import { validateAsset, type AssetFormValues, type Errors } from "../../lib/validation";
import type { Asset } from "../../types";
import { Field, SelectInput, TextArea, TextInput } from "../ui/Field";

export const emptyAsset = (): AssetFormValues => ({
  asset_code: "", asset_name: "", asset_category: "Laptop", brand: "", model: "", serial_number: "",
  purchase_date: todayIST(), purchase_price: "", warranty_expiry_date: "", asset_status: "Available",
  assigned_employee_id: "", notes: "",
});

export const assetToForm = (a: Asset): AssetFormValues => ({
  asset_code: a.asset_code, asset_name: a.asset_name, asset_category: a.asset_category, brand: a.brand, model: a.model,
  serial_number: a.serial_number, purchase_date: a.purchase_date, purchase_price: a.purchase_price.toFixed(2),
  warranty_expiry_date: a.warranty_expiry_date, asset_status: a.asset_status,
  assigned_employee_id: a.assigned_employee_id ? String(a.assigned_employee_id) : "", notes: a.notes ?? "",
});

interface Props {
  id: string;
  initial: AssetFormValues;
  mode: "create" | "edit";
  /** Receives the request body; throw ApiError to show server-side field errors. */
  onSubmit: (body: Record<string, unknown>) => Promise<void>;
  footer?: ReactNode;
}

export function AssetForm({ id, initial, mode, onSubmit }: Props) {
  const [v, setV] = useState<AssetFormValues>(initial);
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string>();
  const employees = useActiveEmployees();

  const set = (k: keyof AssetFormValues, value: string) => {
    setV((s) => ({ ...s, [k]: value }));
    setErrors((e) => ({ ...e, [k]: "" }));
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(undefined);
    const errs = validateAsset(v);
    setErrors(errs);
    if (Object.values(errs).some(Boolean)) {
      setFormError("Please fix the highlighted fields.");
      return;
    }
    const body: Record<string, unknown> = {
      asset_code: v.asset_code.trim(), asset_name: v.asset_name.trim(), asset_category: v.asset_category,
      brand: v.brand.trim(), model: v.model.trim(), serial_number: v.serial_number.trim(),
      purchase_date: v.purchase_date, purchase_price: v.purchase_price.trim(), warranty_expiry_date: v.warranty_expiry_date,
      notes: v.notes.trim() || null,
    };
    if (mode === "create") {
      body.asset_status = v.assigned_employee_id ? "Available" : v.asset_status;
      if (v.assigned_employee_id) body.assigned_employee_id = Number(v.assigned_employee_id);
    } else {
      // edit: only send changed fields
      (Object.keys(body) as (keyof AssetFormValues)[]).forEach((k) => {
        const before = k === "notes" ? initial.notes.trim() || null : (initial[k] as string);
        if (body[k] === before) delete body[k];
      });
      if (Object.keys(body).length === 0) return onSubmit({});
    }
    try {
      await onSubmit(body);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrors(err.fieldErrors);
        setFormError(err.message);
      } else setFormError("Unexpected error. Please try again.");
    }
  };

  const assignOptions = (employees.data ?? []).map((e) => ({ value: String(e.id), label: `${e.employee_name} · ${e.employee_id} (${e.department})` }));

  return (
    <form id={id} onSubmit={submit} noValidate className="space-y-6">
      {formError && <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700" role="alert">{formError}</div>}

      <fieldset>
        <legend className="mb-3 text-sm font-semibold text-slate-900">Identification</legend>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Asset name" name="asset_name" error={errors.asset_name} required className="sm:col-span-2">
            <TextInput name="asset_name" value={v.asset_name} invalid={!!errors.asset_name} onChange={(e) => set("asset_name", e.target.value)} placeholder='e.g. MacBook Pro 14"' />
          </Field>
          <Field label="Asset ID" name="asset_code" error={errors.asset_code} required hint="Must be unique, e.g. AST-0042">
            <TextInput name="asset_code" value={v.asset_code} invalid={!!errors.asset_code} onChange={(e) => set("asset_code", e.target.value)} placeholder="AST-0042" />
          </Field>
          <Field label="Category" name="asset_category" error={errors.asset_category} required>
            <SelectInput name="asset_category" value={v.asset_category} options={ASSET_CATEGORIES} onChange={(e) => set("asset_category", e.target.value)} />
          </Field>
          <Field label="Brand" name="brand" error={errors.brand} required>
            <TextInput name="brand" value={v.brand} invalid={!!errors.brand} onChange={(e) => set("brand", e.target.value)} placeholder="Apple, Dell, Lenovo…" />
          </Field>
          <Field label="Model" name="model" error={errors.model} required>
            <TextInput name="model" value={v.model} invalid={!!errors.model} onChange={(e) => set("model", e.target.value)} />
          </Field>
          <Field label="Serial number" name="serial_number" error={errors.serial_number} required className="sm:col-span-2">
            <TextInput name="serial_number" value={v.serial_number} invalid={!!errors.serial_number} onChange={(e) => set("serial_number", e.target.value)} className="font-mono" />
          </Field>
        </div>
      </fieldset>

      <fieldset>
        <legend className="mb-3 text-sm font-semibold text-slate-900">Purchase & warranty</legend>
        <div className="grid gap-4 sm:grid-cols-3">
          <Field label="Purchase date" name="purchase_date" error={errors.purchase_date} required>
            <TextInput name="purchase_date" type="date" max={todayIST()} value={v.purchase_date} invalid={!!errors.purchase_date} onChange={(e) => set("purchase_date", e.target.value)} />
          </Field>
          <Field label="Purchase price (₹)" name="purchase_price" error={errors.purchase_price} required>
            <TextInput name="purchase_price" type="number" min="0.01" step="0.01" inputMode="decimal" value={v.purchase_price} invalid={!!errors.purchase_price} onChange={(e) => set("purchase_price", e.target.value)} placeholder="0.00" />
          </Field>
          <Field label="Warranty expiry" name="warranty_expiry_date" error={errors.warranty_expiry_date} required>
            <TextInput name="warranty_expiry_date" type="date" min={v.purchase_date || undefined} value={v.warranty_expiry_date} invalid={!!errors.warranty_expiry_date} onChange={(e) => set("warranty_expiry_date", e.target.value)} />
          </Field>
        </div>
      </fieldset>

      {mode === "create" && (
        <fieldset>
          <legend className="mb-3 text-sm font-semibold text-slate-900">Status & assignment</legend>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Initial status" name="asset_status" hint="New assets default to Available.">
              <SelectInput name="asset_status" value={v.assigned_employee_id ? "Available" : v.asset_status} disabled={!!v.assigned_employee_id}
                options={SETTABLE_ASSET_STATUSES} onChange={(e) => set("asset_status", e.target.value)} />
            </Field>
            <Field label="Assign to (optional)" name="assigned_employee_id" error={errors.assigned_employee_id} hint="Only active employees are listed. Status becomes Assigned.">
              <SelectInput name="assigned_employee_id" value={v.assigned_employee_id} placeholder="— Not assigned —" options={assignOptions}
                disabled={v.asset_status !== "Available"} onChange={(e) => set("assigned_employee_id", e.target.value)} />
            </Field>
          </div>
        </fieldset>
      )}

      <Field label="Additional notes" name="notes" error={errors.notes}>
        <TextArea name="notes" value={v.notes} onChange={(e) => set("notes", e.target.value)} placeholder="Condition, accessories, location…" maxLength={2000} />
      </Field>
    </form>
  );
}
