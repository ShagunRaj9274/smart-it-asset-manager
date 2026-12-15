import clsx from "clsx";
import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

interface FieldProps {
  label: string;
  name: string;
  error?: string;
  hint?: ReactNode;
  required?: boolean;
  children: ReactNode;
  className?: string;
}

export function Field({ label, name, error, hint, required, children, className }: FieldProps) {
  return (
    <div className={className}>
      <label htmlFor={name} className="label">
        {label} {required && <span className="text-rose-500">*</span>}
      </label>
      {children}
      {error ? (
        <p className="mt-1.5 text-xs font-medium text-rose-600" role="alert">{error}</p>
      ) : hint ? (
        <p className="mt-1.5 text-xs text-slate-500">{hint}</p>
      ) : null}
    </div>
  );
}

export function TextInput({ invalid, className, ...rest }: InputHTMLAttributes<HTMLInputElement> & { invalid?: boolean }) {
  return <input id={rest.name} className={clsx("input", invalid && "input-error", className)} aria-invalid={invalid} {...rest} />;
}

export function SelectInput({
  invalid, className, options, placeholder, ...rest
}: SelectHTMLAttributes<HTMLSelectElement> & { invalid?: boolean; options: (string | { value: string; label: string })[]; placeholder?: string }) {
  return (
    <select id={rest.name} className={clsx("input pr-8", invalid && "input-error", className)} aria-invalid={invalid} {...rest}>
      {placeholder !== undefined && <option value="">{placeholder}</option>}
      {options.map((o) =>
        typeof o === "string" ? <option key={o} value={o}>{o}</option> : <option key={o.value} value={o.value}>{o.label}</option>,
      )}
    </select>
  );
}

export function TextArea({ invalid, className, ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement> & { invalid?: boolean }) {
  return <textarea id={rest.name} rows={3} className={clsx("input resize-y", invalid && "input-error", className)} {...rest} />;
}

export function Toggle({ checked, onChange, label, name }: { checked: boolean; onChange: (v: boolean) => void; label: string; name: string }) {
  return (
    <label htmlFor={name} className="inline-flex cursor-pointer items-center gap-3 select-none">
      <button
        id={name}
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        className={clsx(
          "relative inline-flex h-6 w-11 shrink-0 rounded-full transition-colors focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-brand-100",
          checked ? "bg-brand-600" : "bg-slate-300",
        )}
      >
        <span className={clsx("absolute top-0.5 left-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform", checked && "translate-x-5")} />
      </button>
      <span className="text-sm font-medium text-slate-700">{label}</span>
    </label>
  );
}
