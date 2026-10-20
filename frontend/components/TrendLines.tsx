"use client";

import { useState } from "react";

// One clearly different colour per line. Deliberately not red or green, so a line is never read as a rise or a
// decline flag; the change colours stay on the change chips.
const SERIES = ["#1f6fd1", "#f08c00", "#8e44c9", "#0ca5b8", "#e0569b"];

export interface TrendSeries {
  id: string;
  label: string;
  values: (string | null)[]; // formatted means, one per x; null = hidden year
  detail: React.ReactNode; // shown in the strip under the chart while the line is pointed at
}

/** A few lines on one wide chart (survey years across, mean up), legend on top. Meant for comparing trends, so it
 *  takes at most SERIES.length lines; the caller keeps to that. Pointing anywhere shows a guide line at the nearest
 *  year with each line's value in the strip below; pointing at a line or legend entry shows its details there. */
export function TrendLines({ xs, series, label, onRemove }: { xs: string[]; series: TrendSeries[]; label: string; onRemove?: (id: string) => void }) {
  const [hover, setHover] = useState<string | null>(null);
  const [col, setCol] = useState<number | null>(null);
  const lines = series.slice(0, SERIES.length);

  const nums = lines.flatMap((s) => s.values).filter((v): v is string => v != null).map(Number);
  if (!nums.length) return <p className="t-small text-muted">No results to draw.</p>;
  const range = Math.max(...nums) - Math.min(...nums);
  const step = range > 1.2 ? 0.5 : range > 0.5 ? 0.25 : 0.1;
  const lo = Math.floor((Math.min(...nums) - 0.02) / step) * step;
  const hi = Math.ceil((Math.max(...nums) + 0.02) / step) * step;
  const ticks = Array.from({ length: Math.round((hi - lo) / step) + 1 }, (_, i) => lo + i * step);

  const W = 960, H = 340, PL = 44, PR = 24, PT = 18, PB = 34;
  const x = (i: number) => PL + (i * (W - PL - PR)) / Math.max(1, xs.length - 1);
  const y = (v: number) => PT + ((hi - v) * (H - PT - PB)) / (hi - lo || 1);
  const color = (i: number) => SERIES[i];
  const points = (s: TrendSeries) => s.values.map((v, i) => (v == null ? null : ([x(i), y(Number(v))] as const)));
  const path = (s: TrendSeries) =>
    points(s)
      .filter(Boolean)
      .map((p, i) => `${i ? "L" : "M"}${p![0]},${p![1]}`)
      .join(" ");
  const active = lines.find((s) => s.id === hover);
  const year = col ?? xs.length - 1; // the strip shows the latest year until the manager points elsewhere
  const atYear = lines
    .map((s, i) => ({ s, i, v: s.values[year] }))
    .filter((r) => r.v != null)
    .sort((a, b) => Number(b.v) - Number(a.v));

  const onMove = (e: React.MouseEvent<SVGSVGElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - r.left) * W) / r.width;
    setCol(Math.max(0, Math.min(xs.length - 1, Math.round(((px - PL) / (W - PL - PR)) * (xs.length - 1)))));
  };
  const leave = () => {
    setHover(null);
    setCol(null);
  };
  // Draw the pointed-at line last so it sits on top.
  const order = lines.map((s, i) => ({ s, i })).sort((a, b) => Number(a.s.id === hover) - Number(b.s.id === hover));

  return (
    <div>
      <ul className="mb-3 flex flex-wrap gap-x-1 gap-y-1" aria-label="Lines in the chart" onMouseLeave={() => setHover(null)}>
        {lines.map((s, i) => (
          <li
            key={s.id}
            onMouseEnter={() => setHover(s.id)}
            className={`group flex items-center gap-1.5 rounded-full py-0.5 pl-2 pr-1 transition-opacity ${hover === s.id ? "bg-soft" : ""} ${hover && hover !== s.id ? "opacity-50" : ""}`}
          >
            <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: color(i) }} aria-hidden />
            <button type="button" onFocus={() => setHover(s.id)} onBlur={() => setHover(null)} className="t-small cursor-default whitespace-nowrap text-left">
              <span className="font-semibold">{s.id}</span> <span className="text-muted">{s.label}</span>
            </button>
            {onRemove && (
              <button
                type="button"
                aria-label={`Remove ${s.id}`}
                onClick={() => onRemove(s.id)}
                className="cursor-pointer rounded-full px-1 text-muted opacity-0 hover:bg-chip hover:text-ink focus:opacity-100 group-hover:opacity-100"
              >
                ×
              </button>
            )}
          </li>
        ))}
      </ul>

      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label={label} onMouseMove={onMove} onMouseLeave={leave}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={PL} x2={W - PR} y1={y(t)} y2={y(t)} stroke="var(--line)" />
            <text x={PL - 10} y={y(t) + 4} textAnchor="end" className="fill-[var(--muted)] text-[12px]">
              {step < 0.25 ? t.toFixed(1) : t.toFixed(2).replace(/0$/, "")}
            </text>
          </g>
        ))}
        {xs.map((lab, i) => (
          <text key={lab} x={x(i)} y={H - 10} textAnchor="middle" className={`text-[12px] ${col === i ? "fill-[var(--ink)] font-semibold" : "fill-[var(--muted)]"}`}>
            {lab}
          </text>
        ))}
        {col != null && <line x1={x(col)} x2={x(col)} y1={PT} y2={H - PB} stroke="var(--muted)" strokeWidth={1} />}
        {order.map(({ s, i }) => {
          const on = hover === s.id;
          const pts = points(s);
          return (
            <g key={s.id} style={{ opacity: hover != null && !on ? 0.2 : 1, transition: "opacity 150ms" }}>
              <path d={path(s)} fill="none" stroke={color(i)} strokeWidth={on ? 3.5 : 2.5} strokeLinejoin="round" strokeLinecap="round" />
              {on &&
                pts.map(
                  (p, j) =>
                    p && (
                      <text key={`v${j}`} x={p[0]} y={p[1] - 10} textAnchor="middle" className="text-[12px] font-semibold" style={{ fill: color(i) }}>
                        {s.values[j]}
                      </text>
                    ),
                )}
              {pts.map((p, j) => p && <circle key={j} cx={p[0]} cy={p[1]} r={on || j === col ? 4.5 : 3} fill={color(i)} stroke="var(--surface)" strokeWidth={1.5} />)}
              {/* wide invisible line: easy to point at */}
              <path d={path(s)} fill="none" stroke="transparent" strokeWidth={14} className="cursor-pointer" onMouseEnter={() => setHover(s.id)} onMouseLeave={() => setHover(null)} />
            </g>
          );
        })}
      </svg>

      {/* Strip under the chart, never on top of the lines: the pointed-at line, or every line in one year */}
      <div className="mt-2 min-h-[64px] rounded-lg bg-soft px-4 py-3" role="status">
        {active ? (
          <div className="flex gap-3">
            <span className="w-1 shrink-0 rounded-full" style={{ background: color(lines.indexOf(active)) }} aria-hidden />
            <div className="min-w-0 flex-1">{active.detail}</div>
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
            <span className="t-small font-semibold">{xs[year]}</span>
            {atYear.map(({ s, i, v }) => (
              <span key={s.id} className="t-small flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full" style={{ background: color(i) }} aria-hidden />
                <span className="font-semibold">{s.id}</span> {v}
              </span>
            ))}
            <span className="t-caption ml-auto text-muted">Point at a line for its details</span>
          </div>
        )}
      </div>
    </div>
  );
}
