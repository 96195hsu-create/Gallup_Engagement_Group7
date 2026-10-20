"use client";

import { useRef, useState } from "react";

// One colour per item. Deliberately not red or green, so a line is never read as a rise or a decline flag;
// the change colours stay on the change chip inside the detail box.
const SERIES = ["#2563eb", "#d97706", "#7c3aed", "#0891b2", "#db2777", "#475569", "#a16207", "#0f766e", "#9333ea", "#1d4ed8", "#c2410c", "#4d7c0f", "#6b21a8"];

export interface TrendSeries {
  id: string;
  label: string;
  values: (string | null)[]; // formatted means, one per x; null = hidden year
  detail: React.ReactNode; // what the box shows when the line is pointed at
}

/** Several items on one line chart (survey years across, mean up). Pointing at a line or its legend entry
 *  highlights it and opens a small box with its colour and a short description. Values are only placed. */
export function MultiTrend({ xs, series, label }: { xs: string[]; series: TrendSeries[]; label: string }) {
  // The item pointed at and where its box opens (px inside the chart), measured in the event handlers.
  const [hover, setHoverState] = useState<{ id: string; left: number; top: number } | null>(null);
  const wrap = useRef<HTMLDivElement>(null);

  const nums = series.flatMap((s) => s.values).filter((v): v is string => v != null).map(Number);
  if (!nums.length) return <p className="t-small text-muted">No results to draw for these items.</p>;
  const range = Math.max(...nums) - Math.min(...nums);
  const step = range > 1.2 ? 0.5 : range > 0.5 ? 0.2 : 0.1;
  const lo = Math.floor((Math.min(...nums) - step / 2) / step) * step;
  const hi = Math.ceil((Math.max(...nums) + step / 2) / step) * step;
  const ticks = Array.from({ length: Math.round((hi - lo) / step) + 1 }, (_, i) => lo + i * step);

  const W = 900, H = 300, PL = 46, PR = 60, PT = 14, PB = 34;
  const x = (i: number) => PL + (i * (W - PL - PR)) / Math.max(1, xs.length - 1);
  const y = (v: number) => PT + ((hi - v) * (H - PT - PB)) / (hi - lo || 1);
  const color = (i: number) => SERIES[i % SERIES.length];
  const points = (s: TrendSeries) => s.values.map((v, i) => (v == null ? null : ([x(i), y(Number(v))] as const)));
  const path = (s: TrendSeries) =>
    points(s)
      .filter(Boolean)
      .map((p, i) => `${i ? "L" : "M"}${p![0]},${p![1]}`)
      .join(" ");

  const active = series.findIndex((s) => s.id === hover?.id);

  /** Open the box next to (x, y) px, kept inside the chart. Without a point, next to the line's last value. */
  const show = (id: string, at?: { x: number; y: number }) => {
    const w = wrap.current?.clientWidth ?? W;
    let p = at;
    if (!p) {
      const s = series.find((t) => t.id === id);
      const last = s ? points(s).filter(Boolean).pop() : null;
      p = last ? { x: (last[0] / W) * w, y: (last[1] / W) * w } : { x: w / 2, y: 40 };
    }
    setHoverState({ id, left: Math.min(Math.max(8, p.x + 14), w - 288), top: Math.max(0, p.y - 10) });
  };
  const point = (id: string) => (e: React.MouseEvent) => {
    const r = wrap.current!.getBoundingClientRect();
    show(id, { x: e.clientX - r.left, y: e.clientY - r.top });
  };
  const leave = () => setHoverState(null);

  return (
    <div ref={wrap} className="relative">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label={label}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={PL} x2={W - PR} y1={y(t)} y2={y(t)} stroke="var(--line)" />
            <text x={PL - 8} y={y(t) + 4} textAnchor="end" className="fill-[var(--muted)] text-[12px]">
              {t.toFixed(1)}
            </text>
          </g>
        ))}
        {xs.map((label, i) => (
          <text key={label} x={x(i)} y={H - 10} textAnchor="middle" className="fill-[var(--muted)] text-[12px]">
            {label}
          </text>
        ))}
        {series.map((s, i) => {
          const on = hover?.id === s.id;
          const dim = hover != null && !on;
          const pts = points(s);
          const last = pts.filter(Boolean).pop();
          return (
            <g key={s.id} style={{ opacity: dim ? 0.18 : 1, transition: "opacity 150ms" }}>
              <path d={path(s)} fill="none" stroke={color(i)} strokeWidth={on ? 3.5 : 2.5} strokeLinejoin="round" />
              {pts.map((p, j) => p && <circle key={j} cx={p[0]} cy={p[1]} r={on ? 5 : 3.5} fill={color(i)} />)}
              {last && (
                <text x={last[0] + 8} y={last[1] + 4} className="text-[12px] font-semibold" style={{ fill: color(i) }}>
                  {s.id}
                </text>
              )}
              {/* wide invisible line: easy to point at */}
              <path d={path(s)} fill="none" stroke="transparent" strokeWidth={16} className="cursor-pointer" onMouseMove={point(s.id)} onMouseLeave={leave} />
            </g>
          );
        })}
      </svg>

      <ul className="mt-2 flex flex-wrap justify-center gap-x-5 gap-y-1.5" aria-label="Items in the chart">
        {series.map((s, i) => (
          <li key={s.id}>
            <button
              type="button"
              onMouseEnter={() => show(s.id)}
              onMouseLeave={leave}
              onFocus={() => show(s.id)}
              onBlur={leave}
              className={`t-small flex cursor-default items-center gap-2 rounded-md px-1.5 py-0.5 ${hover?.id === s.id ? "bg-soft" : ""}`}
            >
              <span className="h-[3px] w-5 rounded-full" style={{ background: color(i) }} aria-hidden />
              <span className="font-semibold">{s.id}</span>
              <span className="text-muted">{s.label}</span>
            </button>
          </li>
        ))}
      </ul>

      {hover && active >= 0 && (
        <div
          role="status"
          className="pointer-events-none absolute z-20 w-[272px] overflow-hidden rounded-[10px] border border-line bg-surface shadow-lg"
          style={{ left: hover.left, top: hover.top }}
        >
          <div className="h-1.5" style={{ background: color(active) }} aria-hidden />
          <div className="p-3">{series[active].detail}</div>
        </div>
      )}
    </div>
  );
}
