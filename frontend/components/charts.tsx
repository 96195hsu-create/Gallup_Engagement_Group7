// Inline SVG charts. They place values the backend already formatted; every value is also printed as text.
import { changeKind, unsigned } from "@/lib/format";
import { KIND_BAR } from "./ui";

/** Line over survey years with the value above each point and n under each year.
 *  `next` adds a dashed segment to a "?" for the survey that has not happened yet. */
export function TrendChart({
  points,
  color = "var(--brand)",
  next,
  label,
  height = 150,
}: {
  points: { x: string; value: string | null; sub?: string }[];
  color?: string;
  next?: string;
  label: string;
  height?: number;
}) {
  const shown = points.filter((p) => p.value);
  if (shown.length < 2) return <p className="t-small text-muted">Not enough surveys above the privacy threshold to draw a trend.</p>;
  const vals = shown.map((p) => Number(p.value));
  const lo = Math.min(...vals), hi = Math.max(...vals);
  const cols = points.length + (next ? 1 : 0);
  const W = 560, PX = 30, TOP = 26, H = height;
  const x = (i: number) => PX + (i * (W - 2 * PX)) / Math.max(1, cols - 1);
  const y = (v: number) => TOP + ((hi - v) * (H - TOP - 34)) / (hi - lo || 1);
  const pts = points.map((p, i) => (p.value ? ([x(i), y(Number(p.value))] as const) : null));
  const line = pts.filter(Boolean).map((p, i) => `${i ? "L" : "M"}${p![0]},${p![1]}`).join(" ");
  const last = pts[pts.length - 1];
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label={label}>
      <line x1={PX - 10} x2={W - PX + 10} y1={H - 26} y2={H - 26} stroke="var(--line)" />
      <path d={line} fill="none" stroke={color} strokeWidth="2.2" />
      {next && last && (
        <>
          <path d={`M${last[0]},${last[1]} L${x(points.length)},${last[1]}`} stroke="var(--muted)" strokeDasharray="4 4" fill="none" />
          <circle cx={x(points.length)} cy={last[1]} r="5" fill="var(--surface)" stroke="var(--muted)" strokeDasharray="2 2" />
          <text x={x(points.length)} y={last[1] - 11} textAnchor="middle" className="fill-[var(--muted)] text-[13px]">?</text>
          <text x={x(points.length)} y={H - 8} textAnchor="middle" className="fill-[var(--muted)] text-[12px]">{next}</text>
        </>
      )}
      {points.map((p, i) => {
        const pt = pts[i];
        const isLast = i === points.length - 1;
        return (
          <g key={p.x}>
            {pt && (
              <>
                <circle cx={pt[0]} cy={pt[1]} r="5" fill={isLast ? color : "var(--surface)"} stroke={color} strokeWidth="2" />
                <text x={pt[0]} y={pt[1] - 11} textAnchor="middle" className={`fill-[var(--ink)] text-[13px] ${isLast ? "font-semibold" : ""}`}>
                  {p.value}
                </text>
              </>
            )}
            <text x={x(i)} y={H - 8} textAnchor="middle" className="fill-[var(--muted)] text-[12px]">
              {p.x}
              {p.sub ? ` · ${p.sub}` : ""}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

/** Change by item, sorted by change, with a dashed line at the decline flag (−0.15). Only flagged items are red. */
export function DivergingBars({ rows }: { rows: { id: string; change: string; decline: boolean }[] }) {
  const data = rows
    .filter((r) => r.change && r.change !== "—")
    .map((r) => ({ ...r, v: Number(r.change.replace("−", "-")) }))
    .sort((a, b) => b.v - a.v);
  if (!data.length) return <p className="t-small text-muted">No earlier survey to compare with.</p>;
  const max = Math.max(0.2, ...data.map((d) => Math.abs(d.v)));
  const W = 460, LABEL = 44, ROW = 26, TOP = 22;
  const zero = LABEL + (W - LABEL) * (max / (2 * max)); // symmetric scale around 0
  const sx = (v: number) => (v / max) * ((W - LABEL) / 2 - 40);
  const flagX = zero + sx(-0.15);
  const H = TOP + data.length * ROW + 6;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Change since the previous survey for every item">
      <line x1={zero} x2={zero} y1={TOP - 6} y2={H} stroke="var(--line)" />
      <text x={zero} y={12} textAnchor="middle" className="fill-[var(--muted)] text-[11px]">0</text>
      <line x1={flagX} x2={flagX} y1={TOP - 6} y2={H} stroke="var(--flag-bar)" strokeDasharray="3 3" />
      <text x={flagX} y={12} textAnchor="middle" className="fill-[var(--flag-fg)] text-[11px]">Decline flag −0.15</text>
      {data.map((d, i) => {
        const kind = changeKind(d.change, d.decline);
        const yy = TOP + i * ROW;
        const w = Math.abs(sx(d.v));
        const x0 = d.v >= 0 ? zero : zero - w;
        const text = d.v >= 0 ? `+${unsigned(d.change)}` : `−${unsigned(d.change)}`;
        return (
          <g key={d.id}>
            <text x={4} y={yy + 14} className="text-[12px] font-semibold" style={{ fill: kind === "flag" ? "var(--flag-fg)" : kind === "fall" ? "var(--fall-fg)" : "var(--rise-fg)" }}>
              {d.id}
            </text>
            <rect x={x0} y={yy + 3} width={Math.max(w, 2)} height={ROW - 10} rx="2" fill={KIND_BAR[kind]} />
            <text
              x={d.v >= 0 ? x0 + w + 5 : x0 - 5}
              y={yy + 14}
              textAnchor={d.v >= 0 ? "start" : "end"}
              className="text-[11px]"
              style={{ fill: kind === "flag" ? "var(--flag-fg)" : "var(--muted)" }}
            >
              {text}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

/** Previous (hollow) and current (filled) on a shared, zoomed scale. */
export function DotPair({ mean, prev, lo, hi, kind }: { mean: string; prev: string | null; lo: number; hi: number; kind: ReturnType<typeof changeKind> }) {
  const pos = (v: string) => `${Math.min(100, Math.max(0, ((Number(v) - lo) / (hi - lo || 1)) * 100))}%`;
  return (
    <div className="relative h-4 w-full min-w-[90px]" aria-hidden>
      <div className="absolute top-[7px] h-px w-full bg-line" />
      {prev && (
        <div
          className="absolute top-[7px] h-[2px]"
          style={{
            left: `min(${pos(prev)}, ${pos(mean)})`,
            width: `calc(max(${pos(prev)}, ${pos(mean)}) - min(${pos(prev)}, ${pos(mean)}))`,
            background: KIND_BAR[kind],
          }}
        />
      )}
      {prev && <span className="absolute top-[3px] h-2.5 w-2.5 -translate-x-1/2 rounded-full border-[1.5px] border-muted bg-surface" style={{ left: pos(prev) }} />}
      <span className="absolute top-[3px] h-2.5 w-2.5 -translate-x-1/2 rounded-full bg-ink" style={{ left: pos(mean) }} />
    </div>
  );
}

/** Mini diverging bar for one change (Score record rows). */
export function MiniBar({ change, decline }: { change: string; decline: boolean }) {
  if (!change || change === "—") return <span className="t-caption text-muted">—</span>;
  const v = Number(change.replace("−", "-"));
  const kind = changeKind(change, decline);
  const w = Math.min(32, Math.max(3, Math.abs(v) * 180));
  return (
    <svg width="72" height="14" aria-hidden>
      <line x1="36" x2="36" y1="0" y2="14" stroke="var(--line)" />
      <rect x={v >= 0 ? 36 : 36 - w} y="3" width={w} height="8" rx="1.5" fill={KIND_BAR[kind]} />
    </svg>
  );
}

/** Donut of action COUNTS with a legend list beside it (each status: a label pill and a coloured count pill).
 *  Counts only, never a percentage, so completion is not read as a score (ui_reference B, I). */
export function StatusDonut({
  segments,
  label,
}: {
  segments: { label: string; count: number; color: string; dark?: boolean; note?: string }[];
  label: string;
}) {
  const total = segments.reduce((n, s) => n + s.count, 0);
  const S = 220, C = S / 2, R = 70, W = 26;
  const circ = 2 * Math.PI * R;
  // Each arc starts where the previous ones end (fraction of the circle from 12 o'clock, clockwise).
  const fracs = segments.map((s) => (total ? s.count / total : 0));
  const arcs = segments.map((s, i) => ({ ...s, frac: fracs[i], start: fracs.slice(0, i).reduce((a, b) => a + b, 0) }));
  const aria = `${label}: ${segments.map((s) => `${s.count} ${s.label.toLowerCase()}`).join(", ")}`;
  return (
    <div className="flex flex-wrap items-center gap-x-10 gap-y-4">
      <svg width={S} height={S} viewBox={`0 0 ${S} ${S}`} role="img" aria-label={aria} className="shrink-0">
        <circle cx={C} cy={C} r={R} fill="none" stroke="var(--chip)" strokeWidth={W} />
        {arcs.map((a) =>
          a.count ? (
            <circle
              key={a.label}
              cx={C}
              cy={C}
              r={R}
              fill="none"
              stroke={a.color}
              strokeWidth={W}
              strokeDasharray={`${Math.max(a.frac * circ - 2, 0)} ${circ}`}
              strokeDashoffset={-a.start * circ}
              transform={`rotate(-90 ${C} ${C})`}
            />
          ) : null,
        )}
        {arcs.map((a) => {
          if (!a.count) return null;
          const mid = (a.start + a.frac / 2) * 2 * Math.PI - Math.PI / 2;
          const p = (r: number) => [C + r * Math.cos(mid), C + r * Math.sin(mid)] as const;
          const [x1, y1] = p(R + W / 2 + 2);
          const [x2, y2] = p(R + W / 2 + 14);
          const right = Math.cos(mid) >= 0;
          return (
            <g key={`l-${a.label}`}>
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={a.color} strokeWidth="1.2" />
              <text x={x2 + (right ? 4 : -4)} y={y2 + 4} textAnchor={right ? "start" : "end"} className="fill-[var(--muted)] text-[12px] font-semibold">
                {a.count}
              </text>
            </g>
          );
        })}
        <text x={C} y={C - 2} textAnchor="middle" className="fill-[var(--ink)] text-[26px] font-bold">
          {total}
        </text>
        <text x={C} y={C + 18} textAnchor="middle" className="fill-[var(--muted)] text-[12px]">
          actions
        </text>
      </svg>
      <ul className="w-full max-w-[640px] flex-1 space-y-2.5">
        {segments.map((s) => (
          <li key={s.label} className="flex items-center gap-2">
            <span className="t-small flex-1 rounded bg-soft px-3 py-1 font-semibold">{s.label}</span>
            <span className={`t-small min-w-[96px] rounded px-3 py-1 text-right font-bold tabular-nums ${s.dark ? "text-ink" : "text-white"}`} style={{ background: s.color }}>
              {s.count}
            </span>
            {s.note && <span className="t-small w-56 shrink-0 truncate text-muted" title={s.note}>{s.note}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}
