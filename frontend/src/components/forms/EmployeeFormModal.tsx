import { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { useSaveEmployee } from "../../api/hooks";
import { ApiError } from "../../lib/api";
import { DEPARTMENT_SUGGESTIONS, EMPLOYMENT_STATUSES } from "../../lib/constants";
import { validateEmployee, type EmployeeFormValues, type Errors } from "../../lib/validation";
import type { Employee } from "../../types";
import { Button } from "../ui/Button";
import { Field, SelectInput, TextInput } from "../ui/Field";
import { Modal } from "../ui/Modal";

const EMPTY: EmployeeFormValues = { employee_id: "", employee_name: "", email: "", department: "", employment_status: "Active" };

export function EmployeeFormModal({ open, onClose, employee }: { open: boolean; onClose: () => void; employee?: Employee | null }) {
  const [values, setValues] = useState<EmployeeFormValues>(EMPTY);
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string>();
  const save = useSaveEmployee();
  const editing = !!employee;

  useEffect(() => {
    if (!open) return;
    setErrors({});
    setFormError(undefined);
    setValues(
      employee
        ? {
            employee_id: employee.employee_id, employee_name: employee.employee_name, email: employee.email,
            department: employee.department, employment_status: employee.employment_status,
          }
        : EMPTY,
    );
  }, [open, employee]);

  const set = (k: keyof EmployeeFormValues, v: string) => {
    setValues((s) => ({ ...s, [k]: v }));
    setErrors((e) => ({ ...e, [k]: "" }));
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const errs = validateEmployee(values);
    setErrors(errs);
    if (Object.values(errs).some(Boolean)) return;

    // PATCH only what changed when editing
    const body: Record<string, unknown> = {};
    (Object.keys(values) as (keyof EmployeeFormValues)[]).forEach((k) => {
      const v = values[k].trim();
      if (!editing || v !== String(employee![k])) body[k] = v;
    });
    if (editing && Object.keys(body).length === 0) return onClose();

    try {
      const res = await save.mutateAsync({ id: employee?.id, body });
      const msg = res.message ?? "Saved";
      if (msg.includes("still holds")) toast(msg, { icon: "⚠️", duration: 6000 });
      else toast.success(msg);
      onClose();
    } catch (err) {
      if (err instanceof ApiError) {
        setErrors(err.fieldErrors);
        setFormError(err.message);
      } else setFormError("Unexpected error. Please try again.");
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={editing ? `Edit ${employee!.employee_name}` : "Add employee"}
      description={editing ? "Update employee details." : "Employee ID and email must be unique."}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={save.isPending}>Cancel</Button>
          <Button type="submit" form="employee-form" loading={save.isPending}>{editing ? "Save changes" : "Create employee"}</Button>
        </>
      }
    >
      <form id="employee-form" onSubmit={submit} noValidate className="grid gap-4 sm:grid-cols-2">
        {formError && <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700 sm:col-span-2">{formError}</div>}
        <Field label="Employee name" name="employee_name" error={errors.employee_name} required className="sm:col-span-2">
          <TextInput name="employee_name" value={values.employee_name} invalid={!!errors.employee_name} onChange={(e) => set("employee_name", e.target.value)} placeholder="e.g. Priya Raman" autoFocus />
        </Field>
        <Field label="Employee ID" name="employee_id" error={errors.employee_id} required>
          <TextInput name="employee_id" value={values.employee_id} invalid={!!errors.employee_id} onChange={(e) => set("employee_id", e.target.value)} placeholder="EMP-1010" />
        </Field>
        <Field label="Email address" name="email" error={errors.email} required>
          <TextInput name="email" type="email" value={values.email} invalid={!!errors.email} onChange={(e) => set("email", e.target.value)} placeholder="name@company.com" />
        </Field>
        <Field label="Department" name="department" error={errors.department} required>
          <TextInput name="department" list="department-options" value={values.department} invalid={!!errors.department} onChange={(e) => set("department", e.target.value)} placeholder="Engineering" />
          <datalist id="department-options">{DEPARTMENT_SUGGESTIONS.map((d) => <option key={d} value={d} />)}</datalist>
        </Field>
        <Field label="Employment status" name="employment_status" hint="Only active employees can receive new assets.">
          <SelectInput name="employment_status" value={values.employment_status} options={EMPLOYMENT_STATUSES} onChange={(e) => set("employment_status", e.target.value)} />
        </Field>
      </form>
    </Modal>
  );
}
