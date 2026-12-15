import clsx from "clsx";
import type { ReactNode } from "react";

type Tone = "green" | "indigo" | "amber" | "slate" | "red" | "sky" | "violet";

const tones: Record<Tone, string> = {
  green: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  indigo: "bg-brand-50 text-brand-700 ring-brand-600/20",
  amber: "bg-amber-50 text-amber-800 ring-amber-600/20",
  slate: "bg-slate-100 text-slate-600 ring-slate-500/20",
  red: "bg-rose-50 text-rose-700 ring-rose-600/20",
  sky: "bg-sky-50 text-sky-700 ring-sky-600/20",
  violet: "bg-violet-50 text-violet-700 ring-violet-600/20",
};
const dots: Record<Tone, string> = {
  green: "bg-emerald-500", indigo: "bg-brand-500", amber: "bg-amber-500", slate: "bg-slate-400",
  red: "bg-rose-500", sky: "bg-sky-500", violet: "bg-violet-500",
};

export function Badge({ tone = "slate", children, dot = true }: { tone?: Tone; children: ReactNode; dot?: boolean }) {
  return (
    <span className={clsx("inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset whitespace-nowrap", tones[tone])}>
      {dot && <span className={clsx("h-1.5 w-1.5 rounded-full", dots[tone])} />}
      {children}
    </span>
  );
}

const STATUS_TONES: Record<string, Tone> = {
  Available: "green",
  Assigned: "indigo",
  "Under Maintenance": "amber",
  Retired: "slate",
  Active: "green",
  Inactive: "slate",
  Expired: "amber",
  Cancelled: "red",
};

export function StatusBadge({ status }: { status: string }) {
  return <Badge tone={STATUS_TONES[status] ?? "slate"}>{status}</Badge>;
}
