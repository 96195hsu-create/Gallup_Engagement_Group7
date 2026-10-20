"use client";

import { useState } from "react";

// One clearly different colour per item, in list order. Deliberately not red or green, so a line is never read as a
// rise or a decline flag; the change colours stay on the change chips.
const SERIES = ["#1f6fd1", "#f08c00", "#8e44c9", "#0ca5b8", "#e0569b", "#6b4f3a", "#a3a91c", "#2f3a8f", "#7a8a99", "#c96f00", "#00796b", "#c9a0e8", "#242729"];

export interface TrendSeries {
  id: string;
  label: string;
  values: (string | null)[]; // formatted means, one per x; null = hidden year
  chip: React.ReactNode; // shown in the list, e.g. the change chip
  detail: React.ReactNode; // shown in the strip under the chart while the item is pointed at
}

/** Several items on one wide line chart (survey years across, mean up), legend on top, as in a sales-trend chart.
 *  Pointing anywhere on the chart shows a guide line at the nearest year with every item's value in the strip below;
 *  pointing at a line or a legend entry highlights that item and shows its details there instead. Nothing is drawn
 *  on top of the lines, so the chart stays calm even with all 12 items.
 *  Many items sit close together, so with more than FOCUS_AT items only a few keep their colour: every item that fell
 *  0.15 or more, then the biggest risers, up to FOCUS lines. The rest are grey. Clicking a legend entry colours it
 *  (or greys it again). Only highlighting changes; every line and value is still there. */
const FOCUS_AT = 5, FOCUS = 4, GREY = "#c8ccd0";
const VIVID = ["#1f6fd1", "#f08c00", "#8e44c9", "#0ca5b8", "#e0569b", "#a3a91c", "#2f3a8f", "#c96f00"];

export function MultiTrend({ xs, series, label, onRemove }: { xs: string[]; series: TrendSeries[]; label: string; onRemove?: (id: string) => void }) {
  const [hover, setHover] = useState<string | null>(null);
  const [col, setCol] = useState<number | null>(null);
  const [picked, setPicked] = useState<string[] | null>(null); // null: the automatic choice below

  const nums = series.flatMap((s) => s.values).filter((v): v is string => v != null).map(Number);
  if (!nums.length) return <p className="t-small text-muted">No results to draw for these items.</p>;
  const range = Math.max(...nums) - Math.min(...nums);
  const step = range > 1.2 ? 0.5 : range > 0.5 ? 0.25 : 0.1;
  const lo = Math.floor((Math.min(...nums) - 0.02) / step) * step;
  const hi = Math.ceil((Math.max(...nums) + 0.02) / step) * step;
  const ticks = Array.from({ length: Math.round((hi - lo) / step) + 1 }, (_, i) => lo + i * step);

  const W = 960, H = series.length > FOCUS_AT ? 420 : 360, PL = 44, PR = 24, PT = 16, PB = 34;
  const x = (i: number) => PL + (i * (W - PL - PR)) / Math.max(1, xs.length - 1);
  const y = (v: number) => PT + ((hi - v) * (H - PT - PB)) / (hi - lo || 1);
  // Change since the year before, only to choose which lines keep their colour (the shown numbers come from the API).
  const delta = (s: TrendSeries) => {
    const [a, b] = [s.values[s.values.length - 2], s.values[s.values.length - 1]];
    return a == null || b == null ? 0 : Number(b) - Number(a);
  };
  const auto =
    series.length <= FOCUS_AT
      ? series.map((s) => s.id)
      : [...series.filter((s) => delta(s) <= -0.15).sort((a, b) => delta(a) - delta(b)), ...series.filter((s) => delta(s) > -0.15).sort((a, b) => delta(b) - delta(a))]
          .slice(0, FOCUS)
          .map((s) => s.id);
  const focus = picked ?? auto;
  const toggle = (id: string) => setPicked(focus.includes(id) ? focus.filter((x) => x !== id) : [...focus, id]);
  // Few items: each keeps its own colour. Many items: the coloured few get the brightest colours, in focus order,
  // and a grey line being pointed at turns ink.
  const color = (i: number) => {
    const id = series[i].id;
    if (series.length <= FOCUS_AT) return SERIES[i % SERIES.length];
    if (focus.includes(id)) return VIVID[focus.indexOf(id) % VIVID.length];
    return hover === id ? "var(--ink)" : GREY;
  };
  const points = (s: TrendSeries) => s.values.map((v, i) => (v == null ? null : ([x(i), y(Number(v))] as const)));
  const path = (s: TrendSeries) =>
    points(s)
      .filter(Boolean)
      .map((p, i) => `${i ? "L" : "M"}${p![0]},${p![1]}`)
      .join(" ");
  const active = series.find((s) => s.id === hover);
  const year = col ?? xs.length - 1; // the strip shows the latest year until the manager points elsewhere
  const atYear = series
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
  const rank = (id: string) => (id === hover ? 2 : focus.includes(id) ? 1 : 0);
  const order = series.map((s, i) => ({ s, i })).sort((a, b) => rank(a.s.id) - rank(b.s.id));

  return (
    <div>
      {/* Legend: one entry per item; pointing highlights its line, × removes it */}
      {series.length > FOCUS_AT && (
        <p className="t-caption mb-1.5 flex flex-wrap items-center gap-x-2 text-muted">
          <span>{picked ? "Coloured: your choice." : "Coloured: the biggest changes since last year."} Click an item to colour or grey it.</span>
          {picked && (
            <button type="button" onClick={() => setPicked(null)} className="cursor-pointer font-semibold text-action hover:underline">
              Back to biggest changes
            </button>
          )}
        </p>
      )}
      <ul className="mb-3 flex flex-wrap gap-x-1 gap-y-1" aria-label="Items in the chart" onMouseLeave={() => setHover(null)}>
        {series.map((s, i) => (
          <li
            key={s.id}
            onMouseEnter={() => setHover(s.id)}
            className={`group flex items-center gap-1.5 rounded-full py-0.5 pl-2 pr-1 transition-opacity ${hover === s.id ? "bg-soft" : ""} ${hover && hover !== s.id ? "opacity-50" : ""}`}
          >
            <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: color(i) }} aria-hidden />
            <button
              type="button"
              aria-pressed={focus.includes(s.id)}
              onClick={() => toggle(s.id)}
              onFocus={() => setHover(s.id)}
              onBlur={() => setHover(null)}
              className={`t-small cursor-pointer whitespace-nowrap text-left ${focus.includes(s.id) ? "" : "text-muted"}`}
            >
              <span className="font-semibold">{s.id}</span> <span className={focus.includes(s.id) ? "text-muted" : ""}>{s.label}</span>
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
              {t.toFixed(step < 0.25 ? 1 : 2).replace(/0$/, "")}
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
          const dim = hover != null && !on;
          const pts = points(s);
          return (
            <g key={s.id} style={{ opacity: dim ? 0.15 : 1, transition: "opacity 150ms" }}>
              <path d={path(s)} fill="none" stroke={color(i)} strokeWidth={on ? 3 : focus.includes(s.id) ? 2.5 : 1.5} strokeLinejoin="round" strokeLinecap="round" />
              {on && pts.map((p, j) => p && (
                <text key={`v${j}`} x={p[0]} y={p[1] - 10} textAnchor="middle" className="text-[12px] font-semibold" style={{ fill: color(i) }}>
                  {s.values[j]}
                </text>
              ))}
              {pts.map((p, j) => p && (on || j === col) && <circle key={j} cx={p[0]} cy={p[1]} r={on ? 4.5 : 4} fill={color(i)} stroke="var(--surface)" strokeWidth={1.5} />)}
              {/* wide invisible line: easy to point at */}
              <path d={path(s)} fill="none" stroke="transparent" strokeWidth={14} className="cursor-pointer" onMouseEnter={() => setHover(s.id)} onMouseLeave={() => setHover(null)} />
            </g>
          );
        })}
      </svg>

      {/* Strip under the chart, never on top of the lines: the pointed-at item, or every item in one year */}
      <div className="mt-2 min-h-[64px] rounded-lg bg-soft px-4 py-3" role="status">
        {active ? (
          <div className="flex gap-3">
            <span className="w-1 shrink-0 rounded-full" style={{ background: color(series.indexOf(active)) }} aria-hidden />
            <div className="min-w-0 flex-1">{active.detail}</div>
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
            <span className="t-small font-semibold">{xs[year]}</span>
            {atYear.map(({ s, i, v }) => (
              <span key={s.id} className="t-small flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full" style={{ background: color(i) }} aria-hidden />
                <span className="font-semibold">{s.id}</span> {v}
                {year === xs.length - 1 && s.chip}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
