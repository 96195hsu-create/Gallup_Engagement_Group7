"use client";

import { useState } from "react";

// Cell colour by the score itself (1 to 5 scale), not by its change. Steps are display bands only; the numbers
// shown come formatted from the API.
const BANDS = [
  { min: 4.1, bg: "#bfdfcf", name: "Higher score" },
  { min: 3.85, bg: "#e0ece2", name: "" },
  { min: 3.5, bg: "#f5e6bb", name: "Mid-range" },
  { min: 3.0, bg: "#f2d6aa", name: "" },
  { min: -Infinity, bg: "#ecbab4", name: "Lower score" },
];
const band = (v: string | null) => (v == null ? null : BANDS.find((b) => Number(v) >= b.min)!);

export interface HeatSeries {
  id: string;
  label: string;
  values: (string | null)[]; // formatted means, one per year; null = hidden year
  detail: React.ReactNode; // shown in the strip under the heatmap while the row is pointed at
}

/** Selected items as rows, survey years as columns, each cell coloured by its score. Pointing at a cell shows the
 *  item's details and that year's score in a strip under the table, never on top of it. */
export function ScoreHeatmap({ xs, series, label, onRemove }: { xs: string[]; series: HeatSeries[]; label: string; onRemove?: (id: string) => void }) {
  const [at, setAt] = useState<{ id: string; col: number } | null>(null);
  const active = series.find((s) => s.id === at?.id);
  const grid = { gridTemplateColumns: `minmax(7rem, 1.3fr) repeat(${xs.length}, minmax(3.25rem, 1fr))` };

  return (
    <div>
      <div role="table" aria-label={label} onMouseLeave={() => setAt(null)}>
        <div role="row" className="grid gap-1.5 pb-1.5" style={grid}>
          <span role="columnheader" className="t-caption self-end text-muted">
            Item
          </span>
          {xs.map((x, c) => (
            <span key={x} role="columnheader" className={`t-small text-center ${at?.col === c ? "font-semibold text-ink" : "text-muted"}`}>
              {x}
            </span>
          ))}
        </div>
        {series.map((s) => {
          const rowOn = at?.id === s.id;
          return (
            <div key={s.id} role="row" className="group grid gap-1.5 pb-1.5" style={grid}>
              <span role="rowheader" className={`flex min-w-0 items-center gap-1.5 rounded-md px-1.5 ${rowOn ? "bg-soft" : ""}`} title={s.label}>
                <span className="t-small shrink-0 font-semibold">{s.id}</span>
                <span className="t-small min-w-0 flex-1 truncate text-muted">{s.label}</span>
                {onRemove && (
                  <button
                    type="button"
                    aria-label={`Remove ${s.id}`}
                    onClick={() => onRemove(s.id)}
                    className="inline-flex min-h-7 min-w-7 shrink-0 cursor-pointer items-center justify-center rounded text-muted hover:bg-chip hover:text-ink"
                  >
                    ×
                  </button>
                )}
              </span>
              {s.values.map((v, c) => {
                const b = band(v);
                const on = rowOn && at?.col === c;
                return (
                  <button
                    key={c}
                    type="button"
                    role="cell"
                    onMouseEnter={() => setAt({ id: s.id, col: c })}
                    onFocus={() => setAt({ id: s.id, col: c })}
                    className={`t-small h-9 cursor-default rounded-md font-semibold tabular-nums transition-shadow ${on ? "ring-2 ring-ink" : ""}`}
                    style={{ background: b?.bg ?? "var(--soft)" }}
                    aria-label={`${s.id} ${xs[c]}: ${v ?? "hidden"}`}
                  >
                    {v ?? <span className="font-normal text-muted">—</span>}
                  </button>
                );
              })}
            </div>
          );
        })}
      </div>

      <p className="t-caption mt-1 flex flex-wrap items-center justify-center gap-x-4 gap-y-1 text-muted">
        {BANDS.filter((b) => b.name)
          .reverse()
          .map((b) => (
            <span key={b.name} className="flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-sm" style={{ background: b.bg }} aria-hidden /> {b.name}
            </span>
          ))}
        <span>· colour shows the score, not its change</span>
      </p>

      {/* Details of the pointed-at item: a fixed strip under the table */}
      <div className="mt-3 min-h-[64px] rounded-lg bg-soft px-4 py-3" role="status">
        {active && at ? (
          <div className="flex gap-3">
            <span className="w-1 shrink-0 rounded-full" style={{ background: band(active.values[at.col])?.bg ?? "var(--line)" }} aria-hidden />
            <div className="min-w-0 flex-1">
              {active.detail}
              {at.col !== xs.length - 1 && (
                <p className="t-small mt-1 text-muted">
                  {xs[at.col]} score: <span className="font-semibold text-ink">{active.values[at.col] ?? "hidden"}</span>
                </p>
              )}
            </div>
          </div>
        ) : (
          <p className="t-small text-muted">Point at a cell to see that item’s details.</p>
        )}
      </div>
    </div>
  );
}
