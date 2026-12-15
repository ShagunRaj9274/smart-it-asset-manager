// Chart building blocks (Recharts). Conventions:
//  * one series -> one hue, no legend; values in tooltips + axis labels
//  * thin bars with 4px rounded data-ends, recessive grid, slate text (never series colour)
//  * status colours only for status (asset status, "below 50%" utilization)

import {
  Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { MAGNITUDE_COLOR, STATUS_COLORS } from "../../lib/constants";
import { formatINR, formatINRAxis } from "../../lib/format";

const AXIS = { fontSize: 12, fill: "#64748b" };
const GRID = "#eef1f5";

function TooltipBox({ title, rows }: { title: string; rows: [string, string][] }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg">
      <div className="mb-1 font-semibold text-slate-900">{title}</div>
      {rows.map(([k, v]) => (
        <div key={k} className="flex justify-between gap-6 text-slate-600">
          <span>{k}</span>
          <span className="num font-medium text-slate-900">{v}</span>
        </div>
      ))}
    </div>
  );
}

/** Horizontal magnitude bars (e.g. monthly spend by category / provider). */
export function MoneyBars({
  data, height = 260,
}: { data: { name: string; value: number; count?: number; share?: number }[]; height?: number }) {
  const h = Math.max(height, data.length * 34 + 30);
  return (
    <ResponsiveContainer width="100%" height={h}>
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 56, bottom: 4, left: 4 }} barCategoryGap={8}>
        <CartesianGrid horizontal={false} stroke={GRID} />
        <XAxis type="number" tick={AXIS} tickFormatter={formatINRAxis} axisLine={false} tickLine={false} />
        <YAxis type="category" dataKey="name" tick={AXIS} width={150} axisLine={false} tickLine={false} />
        <Tooltip
          cursor={{ fill: "rgba(37,125,224,0.06)" }}
          content={({ active, payload }) =>
            active && payload?.length ? (
              <TooltipBox
                title={payload[0].payload.name}
                rows={[
                  ["Monthly equivalent", formatINR(payload[0].payload.value)],
                  ...(payload[0].payload.share != null ? [["Share of spend", `${payload[0].payload.share}%`] as [string, string]] : []),
                  ...(payload[0].payload.count != null ? [["Subscriptions", String(payload[0].payload.count)] as [string, string]] : []),
                ]}
              />
            ) : null
          }
        />
        <Bar
          dataKey="value"
          fill={MAGNITUDE_COLOR}
          radius={[0, 4, 4, 0]}
          maxBarSize={18}
          label={{ position: "right", fontSize: 11, fill: "#475569", formatter: (v: number) => formatINRAxis(v) }}
        />
      </BarChart>
    </ResponsiveContainer>
  );
}

/** Vertical count bars (e.g. assets per category). */
export function CountBars({ data, height = 240 }: { data: { name: string; count: number; value: number }[]; height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 18, right: 8, bottom: 4, left: -16 }} barCategoryGap="28%">
        <CartesianGrid vertical={false} stroke={GRID} />
        <XAxis dataKey="name" tick={{ ...AXIS, fontSize: 11 }} interval={0} axisLine={false} tickLine={false}
          tickFormatter={(v: string) => (v.length > 11 ? `${v.slice(0, 10)}…` : v)} />
        <YAxis allowDecimals={false} tick={AXIS} axisLine={false} tickLine={false} />
        <Tooltip
          cursor={{ fill: "rgba(37,125,224,0.06)" }}
          content={({ active, payload }) =>
            active && payload?.length ? (
              <TooltipBox
                title={payload[0].payload.name}
                rows={[["Assets", String(payload[0].payload.count)], ["Purchase value", formatINR(payload[0].payload.value)]]}
              />
            ) : null
          }
        />
        <Bar dataKey="count" fill={MAGNITUDE_COLOR} radius={[4, 4, 0, 0]} maxBarSize={36}
          label={{ position: "top", fontSize: 11, fill: "#475569" }} />
      </BarChart>
    </ResponsiveContainer>
  );
}

/** One segmented bar for a part-to-whole of asset statuses, with a labelled legend. */
export function StatusSegments({ data }: { data: { name: string; count: number }[] }) {
  const total = data.reduce((s, d) => s + d.count, 0) || 1;
  return (
    <div>
      <div className="flex h-3 w-full gap-[2px] overflow-hidden rounded-full bg-slate-100" role="img" aria-label="Assets by status">
        {data.map((d) => (
          <div
            key={d.name}
            title={`${d.name}: ${d.count}`}
            style={{ width: `${(d.count / total) * 100}%`, background: STATUS_COLORS[d.name] ?? "#94a3b8" }}
          />
        ))}
      </div>
      <ul className="mt-4 grid grid-cols-2 gap-x-6 gap-y-2.5">
        {data.map((d) => (
          <li key={d.name} className="flex items-center justify-between text-sm">
            <span className="flex items-center gap-2 text-slate-600">
              <span className="h-2.5 w-2.5 rounded-sm" style={{ background: STATUS_COLORS[d.name] ?? "#94a3b8" }} />
              {d.name}
            </span>
            <span className="num font-medium text-slate-900">
              {d.count} <span className="text-xs font-normal text-slate-400">({Math.round((d.count / total) * 100)}%)</span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** License utilization per subscription with a 50% threshold line. */
export function UtilizationBars({
  data,
}: { data: { name: string; pct: number; low: boolean; used: number; total: number }[] }) {
  const h = Math.max(220, data.length * 32 + 40);
  return (
    <ResponsiveContainer width="100%" height={h}>
      <BarChart data={data} layout="vertical" margin={{ top: 16, right: 44, bottom: 4, left: 4 }} barCategoryGap={8}>
        <CartesianGrid horizontal={false} stroke={GRID} />
        <XAxis type="number" domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} tickFormatter={(v) => `${v}%`} tick={AXIS} axisLine={false} tickLine={false} />
        <YAxis type="category" dataKey="name" tick={AXIS} width={170} axisLine={false} tickLine={false} />
        <ReferenceLine x={50} stroke="#ec4647" strokeDasharray="4 4" label={{ value: "50% threshold", position: "top", fontSize: 11, fill: "#be123c" }} />
        <Tooltip
          cursor={{ fill: "rgba(37,125,224,0.06)" }}
          content={({ active, payload }) =>
            active && payload?.length ? (
              <TooltipBox
                title={payload[0].payload.name}
                rows={[
                  ["Utilization", `${payload[0].payload.pct}%`],
                  ["Used / purchased", `${payload[0].payload.used} / ${payload[0].payload.total}`],
                ]}
              />
            ) : null
          }
        />
        <Bar dataKey="pct" radius={[0, 4, 4, 0]} maxBarSize={16}
          label={{ position: "right", fontSize: 11, fill: "#475569", formatter: (v: number) => `${Math.round(v)}%` }}>
          {data.map((d) => (
            <Cell key={d.name} fill={d.low ? "#ec4647" : MAGNITUDE_COLOR} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
