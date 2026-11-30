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
  width = 560, // the drawing's own width: near the width it is shown at, so its text keeps its size
  strong = false, // fill under the line and a halo on the latest point, so the eye lands on now
}: {
  points: { x: string; value: string | null; sub?: string }[];
  color?: string;
  next?: string;
  label: string;
  height?: number;
  width?: number;
  strong?: boolean;
}) {
  const shown = points.filter((p) => p.value);
  if (shown.length < 2) return <p className="t-small text-muted">Not enough surveys above the privacy threshold to draw a trend.</p>;
  const vals = shown.map((p) => Number(p.value));
  const lo = Math.min(...vals), hi = Math.max(...vals);
  const cols = points.length + (next ? 1 : 0);
  const W = width, PX = 30, TOP = 26, H = height;
  const x = (i: number) => PX + (i * (W - 2 * PX)) / Math.max(1, cols - 1);
  const y = (v: number) => TOP + ((hi - v) * (H - TOP - 34)) / (hi - lo || 1);
  const pts = points.map((p, i) => (p.value ? ([x(i), y(Number(p.value))] as const) : null));
  const line = pts.filter(Boolean).map((p, i) => `${i ? "L" : "M"}${p![0]},${p![1]}`).join(" ");
  const last = pts[pts.length - 1];
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label={label}>
      <line x1={PX - 10} x2={W - PX + 10} y1={H - 26} y2={H - 26} stroke="var(--line)" />
      {strong && last && (
        <>
          <path d={`${line} L${last[0]},${H - 26} L${pts.find(Boolean)![0]},${H - 26} Z`} fill={color} opacity="0.12" />
          <circle cx={last[0]} cy={last[1]} r="10" fill={color} opacity="0.2" />
        </>
      )}
      <path d={line} fill="none" stroke={color} strokeWidth={strong ? 2.8 : 2.2} />
      {next && last && (
        <>
          <path d={`M${last[0]},${last[1]} L${x(points.length)},${last[1]}`} stroke="var(--muted)" strokeDasharray="4 4" fill="none" />
          <circle cx={x(points.length)} cy={last[1]} r="5" fill="var(--surface)" stroke="var(--muted)" strokeDasharray="2 2" />
          <text x={x(points.length)} y={last[1] - 11} textAnchor="middle" className="t-caption fill-[var(--muted)]">?</text>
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
                <text x={pt[0]} y={pt[1] - 11} textAnchor="middle" className={`t-caption fill-[var(--ink)] ${isLast ? "font-semibold" : ""}`}>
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

/** Change by item, sorted by change, with a dashed line at the decline flag (−0.15). Only flagged items are red.
 *  Drawn with HTML boxes rather than a scaled SVG, so the text keeps its size however wide the card is. */
export function DivergingBars({ rows }: { rows: { id: string; change: string; decline: boolean }[] }) {
  const data = rows
    .filter((r) => r.change && r.change !== "—")
    .map((r) => ({ ...r, v: Number(r.change.replace("−", "-")) }))
    .sort((a, b) => b.v - a.v);
  if (!data.length) return <p className="t-small text-muted">No earlier survey to compare with.</p>;
  const max = Math.max(0.2, ...data.map((d) => Math.abs(d.v)));
  const pct = (v: number) => (Math.abs(v) / max) * 40; // % of the bar area per side; the rest leaves room for the number
  const flag = 50 - pct(0.15);
  const guides = (
    <>
      <span className="absolute inset-y-0 left-1/2 w-px bg-line" aria-hidden />
      <span className="absolute inset-y-0 w-0 border-l border-dashed border-flag-bar" style={{ left: `${flag}%` }} aria-hidden />
    </>
  );
  return (
    <div role="img" aria-label="Change since the previous survey for every item" className="t-caption">
      <div className="grid grid-cols-[44px_1fr]">
        <span />
        <div className="relative h-5 text-muted">
          <span className="absolute left-1/2 -translate-x-1/2">0</span>
          <span className="absolute -translate-x-1/2 whitespace-nowrap text-flag" style={{ left: `${flag}%` }}>
            Decline flag −0.15
          </span>
        </div>
      </div>
      {data.map((d) => {
        const kind = changeKind(d.change, d.decline);
        const fg = kind === "flag" ? "text-flag" : kind === "fall" ? "text-flag" : kind === "none" ? "text-fall" : "text-rise";
        const w = Math.max(pct(d.v), 0.4);
        return (
          <div key={d.id} className="grid grid-cols-[44px_1fr] items-center">
            <span className={`font-semibold ${fg}`}>{d.id}</span>
            <div className="relative h-[26px]">
              {guides}
              <span
                className="absolute top-[5px] h-4 rounded-sm"
                style={{ background: KIND_BAR[kind], width: `${w}%`, ...(d.v >= 0 ? { left: "50%" } : { right: "50%" }) }}
                aria-hidden
              />
              <span
                className={`absolute top-1 ${kind === "flag" ? "text-flag" : "text-muted"}`}
                style={d.v >= 0 ? { left: `calc(${50 + w}% + 5px)` } : { right: `calc(${50 + w}% + 5px)` }}
              >
                {d.v >= 0 ? `+${unsigned(d.change)}` : `−${unsigned(d.change)}`}
              </span>
            </div>
          </div>
        );
      })}
    </div>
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
          <li key={s.label} className="flex flex-wrap items-center gap-2 sm:flex-nowrap">
            <span className="t-small flex-1 rounded bg-soft px-3 py-1 font-semibold">{s.label}</span>
            <span className={`t-small min-w-[96px] rounded px-3 py-1 text-right font-bold tabular-nums ${s.dark ? "text-ink" : "text-white"}`} style={{ background: s.color }}>
              {s.count}
            </span>
            {s.note && <span className="t-small w-full truncate text-muted sm:w-56 sm:shrink-0" title={s.note}>{s.note}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}
