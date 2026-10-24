"use client";

import { useState } from "react";
import { StatusDonut } from "@/components/charts";
import { Card, Empty, Note, QPill, Tag } from "@/components/ui";
import { api, type History } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Past = History["past_decisions"][number];
// Where the action stands, as an icon pill (records from the team, not a judgement by the assistant). Execution
// statuses are Not started / In progress / Done (SPEC v1.7, AGENTS rule 19).
const STATUS: Record<string, { label: string; icon: string; cls: string }> = {
  complete: { label: "Done", icon: "✓", cls: "bg-rise-bg text-rise" },
  in_progress: { label: "In progress", icon: "◐", cls: "bg-fall-bg text-fall" },
  planned: { label: "Not started", icon: "○", cls: "bg-chip text-muted" },
};

/** The action's status as last recorded (an old record, so "as of" its last follow-up). */
function StatusPill({ status, asOf }: { status: string; asOf?: string }) {
  const s = STATUS[status] ?? { label: status.replace("_", " "), icon: "•", cls: "bg-chip text-muted" };
  return (
    <span className="flex items-center gap-2">
      {asOf && status !== "complete" && <span className="t-caption text-muted">as of {asOf}</span>}
      <span className={`t-small inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-semibold ${s.cls}`}>
        <span aria-hidden>{s.icon}</span>
        {s.label}
      </span>
    </span>
  );
}

// "Assessment at the time" (SPEC v1.7 3.3): the original record, shown as written on a three-step scale. Never
// combined into a score and never set by the AI.
const VIEWS = [
  { key: "negative", label: "Negative", icon: "▼", on: "bg-flag-bg text-flag" },
  { key: "neutral", label: "Neutral", icon: "●", on: "bg-chip text-ink" },
  { key: "positive", label: "Positive", icon: "▲", on: "bg-rise-bg text-rise" },
];

function TeamView({ view }: { view: string }) {
  return (
    <span className="flex items-center gap-2" aria-label={`Assessment at the time: ${view}`}>
      <span className="t-caption text-muted">Assessment at the time</span>
      <span className="flex rounded-full border border-line p-0.5">
        {VIEWS.map((v) => (
          <span
            key={v.key}
            className={`t-caption flex items-center gap-1 rounded-full px-2 py-0.5 ${v.key === view ? `${v.on} font-semibold` : "text-muted/50"}`}
            aria-hidden
          >
            <span className="text-[9px]">{v.icon}</span>
            {v.key === view && v.label}
          </span>
        ))}
      </span>
    </span>
  );
}

// Each follow-up's result: coloured dot on the timeline and a matching tag.
const OUTCOME: Record<string, { label: string; dot: string; tag: string }> = {
  improved: { label: "▲ Improved", dot: "bg-rise-bar", tag: "bg-rise-bg text-rise" },
  stable: { label: "● Stable", dot: "bg-muted", tag: "bg-chip text-ink" },
  worsened: { label: "▼ Worsened", dot: "bg-flag-bar", tag: "bg-flag-bg text-flag" },
  unclear: { label: "? Unclear", dot: "border-2 border-fall-bar bg-surface", tag: "bg-fall-bg text-fall" },
};

/** Why chosen, as a tiny table: this team, the organization average and the gap (all from the API). */
function Reason({ d }: { d: Past }) {
  const r = d.reason;
  if (!r)
    return (
      <p className="t-small text-muted">
        <span className="t-caption mr-3 font-semibold uppercase tracking-wide">Why chosen</span>
        {d.summary}
      </p>
    );
  const head = "t-caption w-32 px-3 pb-0.5 text-right font-semibold uppercase tracking-wide text-muted";
  const cell = "w-32 px-3 py-0.5 text-right t-small tabular-nums";
  return (
    <table className="border-collapse">
      <thead>
        <tr>
          <th />
          <th />
          <th className={head}>This team</th>
          <th className={head}>Org. average</th>
          <th className={head}>Gap</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td className="t-caption pr-4 font-semibold uppercase tracking-wide text-muted">Why chosen</td>
          <td className="t-caption pr-3 text-muted">
            {r.survey} survey · {r.n} responses
          </td>
          <td className={`${cell} font-semibold`}>{r.team}</td>
          <td className={`${cell} bg-soft`}>{r.org}</td>
          <td className={`${cell} bg-flag-bg font-semibold text-flag`}>{r.gap}</td>
        </tr>
      </tbody>
    </table>
  );
}

/** Horizontal timeline across months: ● meeting, ◆ follow-up review, ◇ review due, and a Today line. */
function Timeline({ past, cycles, today, nextReview, onJump }: { past: Past[]; cycles: History["cycles"]; today: string; nextReview: string | null; onJump: (id: string) => void }) {
  const dates = [...past.map((d) => d.decision_date), ...past.flatMap((d) => d.followups?.map((f) => f.followup_date) ?? []), ...cycles.map((c) => c.started_on), today, nextReview].filter(
    (d): d is string => Boolean(d),
  );
  if (dates.length < 2) return null;
  const t = (d: string) => Date.parse(d);
  const start = new Date(Math.min(...dates.map(t)));
  start.setDate(1);
  const end = new Date(Math.max(...dates.map(t)));
  end.setMonth(end.getMonth() + 1, 1);
  const W = 960, L = 40, R = 40, ROW = 20, BAR = 15;
  const x = (d: string | number) => L + ((Number(typeof d === "string" ? t(d) : d) - start.getTime()) / (end.getTime() - start.getTime())) * (W - L - R);
  const months: Date[] = [];
  for (const m = new Date(start); m <= end; m.setMonth(m.getMonth() + 1)) months.push(new Date(m));
  const step = Math.ceil(months.length / 8);
  const lanes = [...past].reverse();
  const H = 46 + (lanes.length + (cycles.length ? 1 : 0)) * ROW;
  const axisY = H - 26;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full min-w-[640px]" role="img" aria-label="Timeline of decisions, reviews and cycles">
      <line x1={L} x2={W - R} y1={axisY} y2={axisY} stroke="var(--line)" />
      {months.map((m, i) =>
        i % step === 0 ? (
          <g key={m.toISOString()}>
            <line x1={x(m.getTime())} x2={x(m.getTime())} y1={axisY - 4} y2={axisY + 4} stroke="var(--line)" />
            <text x={x(m.getTime())} y={axisY + 17} textAnchor="middle" className="fill-[var(--muted)] text-[11px]">
              {m.toLocaleString("en", { month: "short" })} {m.getFullYear()}
            </text>
          </g>
        ) : null,
      )}
      {lanes.map((d, i) => {
        const y = 16 + i * ROW;
        const endD = d.followups?.length ? d.followups[d.followups.length - 1].followup_date : d.decision_date;
        return (
          <g key={d.decision_id} className="cursor-pointer" onClick={() => onJump(`past-${d.decision_id}`)}>
            <rect x={x(d.decision_date)} y={y} width={Math.max(x(endD) - x(d.decision_date), 8)} height={BAR} rx="3" fill="var(--soft)" stroke="var(--line)" />
            <text x={x(d.decision_date) + 5} y={y + 11.5} className="fill-[var(--ink)] text-[11px] font-semibold">
              {d.issue_focus} · {d.decision_date.slice(0, 7)}
            </text>
            <circle cx={x(d.decision_date)} cy={axisY} r="4" fill="var(--ink)" />
            {d.followups?.map((f) => (
              <path key={f.followup_date} d={`M${x(f.followup_date)},${axisY - 5} l5,5 l-5,5 l-5,-5z`} fill="var(--ink)" />
            ))}
          </g>
        );
      })}
      {cycles.map((c) => {
        const y = 16 + lanes.length * ROW;
        const endX = nextReview ? x(nextReview) : x(today) + 30;
        return (
          <g key={c.cycle_id} className="cursor-pointer" onClick={() => onJump(`cycle-${c.cycle_number}`)}>
            <rect x={x(c.started_on)} y={y} width={Math.max(endX - x(c.started_on), 30)} height={BAR} rx="3" fill="var(--tint)" stroke="var(--brand)" />
            <text x={x(c.started_on) - 6} y={y + 11.5} textAnchor="end" className="fill-[var(--action)] text-[11px] font-semibold">
              Cycle {c.cycle_number}
            </text>
          </g>
        );
      })}
      {nextReview && <path d={`M${x(nextReview)},${axisY - 6} l6,6 l-6,6 l-6,-6z`} fill="var(--surface)" stroke="var(--action)" strokeWidth="2" />}
      <line x1={x(today)} x2={x(today)} y1={4} y2={axisY} stroke="var(--ink)" strokeDasharray="2 3" />
      <text x={x(today) + 4} y={11} className="fill-[var(--ink)] text-[11px]">Today</text>
    </svg>
  );
}

/** Decision history: this app's cycles, then the team's earlier decisions as they were written. Read-only in Demo 0. */
export default function HistoryPage() {
  const { state, m } = useTeam();
  const history = useData(api.history);
  const results = useData(api.results);
  const labels = Object.fromEntries((results?.items ?? []).map((i) => [i.item_id, i.label]));
  const [item, setItem] = useState("all");
  const jump = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

  if (!history) return null;
  const past = history.past_decisions.filter((d) => item === "all" || d.issue_focus === item);
  const items = [...new Set(history.past_decisions.map((d) => d.issue_focus))].sort();
  const actions = history.past_decisions.map((d) => d.action).filter(Boolean) as NonNullable<Past["action"]>[];
  const done = actions.filter((a) => a.status === "complete").length;
  const inProgress = actions.filter((a) => a.status === "in_progress").length;
  const notStarted = actions.length - done - inProgress;
  // Which Q12 items each status covers, e.g. "Q07 ×2, Q06"
  const itemsWith = (match: (s: string) => boolean) => {
    const ids = history.past_decisions.filter((d) => d.action && match(d.action.status)).map((d) => d.issue_focus);
    return [...new Set(ids)].map((id) => {
      const n = ids.filter((x) => x === id).length;
      return n > 1 ? `${id} ×${n}` : id;
    }).join(", ");
  };
  const note = (meaning: string, items: string) => (items ? `${meaning} · ${items}` : meaning);
  const reviews = history.past_decisions.reduce((n, d) => n + (d.followups?.length ?? 0), 0);
  const active = history.cycles.find((c) => c.status === "active");
  const repeated = items.filter((i) => history.past_decisions.filter((d) => d.issue_focus === i).length > 1);

  return (
    <div className="mx-auto w-full max-w-[1040px] space-y-6 pb-12">
      <header className="flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1">
          <h1 className="t-title">Decision history</h1>
          <p className="mt-2 text-[1.0625rem] text-muted">What each cycle chose, did and heard from the team. Newest first.</p>
        </div>
        <label className="flex items-center gap-3 text-muted">
          Q12 item
          <select value={item} onChange={(e) => setItem(e.target.value)} className="min-h-11 px-3 text-ink">
            <option value="all">All items</option>
            {items.map((i) => (
              <option key={i}>{i}</option>
            ))}
          </select>
        </label>
      </header>

      {/* Jump to */}
      <Card className="sticky top-2 z-10 flex flex-wrap items-center gap-2 px-5 py-3">
        <span className="t-small mr-1 font-semibold">Jump to</span>
        {history.cycles.map((c) => (
          <button
            key={c.cycle_id}
            type="button"
            onClick={() => jump(`cycle-${c.cycle_number}`)}
            className={`press inline-flex cursor-pointer items-center gap-2 rounded-full px-4 py-1.5 font-semibold ${c.status === "active" ? "bg-brand text-white" : "border border-line hover:bg-soft"}`}
          >
            Cycle {c.cycle_number}
            {c.status === "active" && <span className="t-caption rounded-full bg-white px-1.5 text-action">Now</span>}
          </button>
        ))}
        {past.slice(0, 4).map((d) => (
          <button key={d.decision_id} type="button" onClick={() => jump(`past-${d.decision_id}`)} className="press inline-flex cursor-pointer items-center gap-2 rounded-full border border-line px-4 py-1.5 hover:bg-soft">
            <span className="font-semibold">{d.issue_focus}</span>
            <span className="t-small text-muted">{d.decision_date.slice(0, 7)}</span>
          </button>
        ))}
      </Card>

      {/* Summary tiles */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="p-5">
          <p className="t-small text-muted">Cycles in this app</p>
          <p className="t-figure mt-1">{history.cycles.length}</p>
          <p className="t-small mt-1 text-muted">
            {history.cycles.filter((c) => c.status !== "active").length} closed, {active ? 1 : 0} current
          </p>
        </Card>
        <Card className="p-5">
          <p className="t-small text-muted">Q12 items worked on before</p>
          <p className="mt-2 flex flex-wrap gap-1.5">
            {items.length ? items.map((i) => <QPill key={i} id={i} />) : <span className="text-muted">None recorded</span>}
          </p>
          {repeated.length > 0 && <p className="t-small mt-2 text-muted">{repeated.join(", ")} more than once</p>}
        </Card>
        <Card className="p-5">
          <p className="t-small text-muted">Follow-up reviews</p>
          <p className="t-figure mt-1">{reviews}</p>
          <p className="t-small mt-1 text-muted">{active?.next_review_date ? `Next one due ${active.next_review_date}` : "Next one is set with the meeting record"}</p>
        </Card>
      </div>
      {/* Action tracking: counts by status, donut + list */}
      <Card className="p-6">
        <h2 className="t-section">Action tracking</h2>
        <p className="t-small mb-4 text-muted">
          <span className="font-semibold text-ink">Actions are the steps the team agreed to try after a survey</span> · counted by status, not
          whether they worked
        </p>
        <StatusDonut
          label="Earlier actions"
          segments={[
            { label: "Done", count: done, color: "var(--brand)", note: note("finished", itemsWith((s) => s === "complete")) },
            {
              label: "In progress",
              count: inProgress,
              color: "var(--fall-bar)",
              dark: true,
              note: note("started, not finished", itemsWith((s) => s === "in_progress")),
            },
            { label: "Not started", count: notStarted, color: "#a3a5a3", note: note("planned, not begun", itemsWith((s) => s !== "complete" && s !== "in_progress")) },
          ]}
        />
      </Card>

      {/* Timeline */}
      <Card className="px-6 py-4">
        <h2 className="t-panel">
          Timeline <span className="t-small font-normal text-muted">· click a band to jump to it</span>
        </h2>
        <div className="mt-2 overflow-x-auto">
          <Timeline past={past} cycles={history.cycles} today={state?.demo_today ?? ""} nextReview={active?.next_review_date ?? null} onJump={jump} />
        </div>
        <p className="t-caption mt-1 flex flex-wrap gap-x-5 text-muted">
          <span>● decision meeting</span>
          <span>◆ follow-up review</span>
          <span>◇ review due</span>
        </p>
      </Card>

      {/* This app's cycles */}
      {history.cycles.map((c) => {
        const current = c.status === "active";
        return (
          <Card key={c.cycle_id} id={`cycle-${c.cycle_number}`} current={current} className="scroll-mt-24 overflow-hidden">
            <div className="flex flex-wrap items-center gap-3 p-6">
              <h2 className="text-[1.1875rem] font-semibold">Cycle {c.cycle_number}</h2>
              {current ? <Tag tone="green">Current cycle</Tag> : <Tag>Closed</Tag>}
              <span className="t-small text-muted">Started {c.started_on}</span>
            </div>
            <div className="grid border-t border-line md:grid-cols-3">
              <div className="border-line p-5 md:border-r">
                <p className="t-small text-muted">Business goal</p>
                <p className="font-semibold">{c.goals.find((g) => !g.replaced_on)?.label ?? "Not set yet"}</p>
                {c.goals.some((g) => g.replaced_on) && (
                  <p className="t-small text-muted">
                    Earlier: {c.goals.filter((g) => g.replaced_on).map((g) => g.label).join(", ")}
                  </p>
                )}
              </div>
              <div className="border-line p-5 md:border-r">
                <p className="t-small text-muted">Team meeting</p>
                <p className="font-semibold">{c.records.find((r) => r.kind.includes("meeting"))?.confirmed_on ?? "Not recorded yet"}</p>
              </div>
              <div className="p-5">
                <p className="t-small text-muted">Record</p>
                <p className="font-semibold">{c.records.length ? `${c.records.length} confirmed, version ${Math.max(...c.records.map((r) => r.version))}` : "Nothing confirmed yet"}</p>
              </div>
            </div>
            <div className="t-small border-t border-line px-6 py-4 text-muted">Commitments and reviews appear after the meeting is recorded.</div>
          </Card>
        );
      })}

      {/* Earlier decisions from the team's records */}
      <h2 className="t-section !mt-10">Earlier decisions</h2>
      <p className="t-small !mt-1 text-muted">{m("ORG_AVERAGE_NOTE")}</p>
      {past.length === 0 && <Empty title="No earlier decisions for this item." />}
      {past.map((d) => {
        const reviews = d.followups ?? [];
        return (
          <Card key={d.decision_id} id={`past-${d.decision_id}`} className="scroll-mt-24 overflow-hidden">
            {/* Header: which item, when, and where the action stands */}
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1 border-b border-line bg-soft px-5 py-3">
              <QPill id={d.issue_focus} />
              <span className="font-semibold">{labels[d.issue_focus] ?? ""}</span>
              <span className="t-small text-muted">Decided {d.decision_date}</span>
              {d.action && (
                <span className="ml-auto">
                  <StatusPill status={d.action.status} asOf={reviews[reviews.length - 1]?.followup_date} />
                </span>
              )}
            </div>

            <div className="grid md:grid-cols-[1.2fr_1fr]">
              {/* Left: the action itself, the one thing to read first */}
              <div className="border-line p-5 md:border-r">
                <p className="t-caption font-semibold uppercase tracking-wide text-muted">What they tried</p>
                <p className="mt-1.5 max-w-[46ch] text-[1.125rem] font-semibold leading-snug">{d.intervention}</p>
                {d.action && (
                  <p className="t-small mt-2 text-muted">
                    {d.action.owner} · due {d.action.due_date}
                  </p>
                )}
              </div>

              {/* Right: what the team said at each follow-up, newest last, as a short timeline */}
              <div className="p-5">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="t-caption font-semibold uppercase tracking-wide text-muted">Follow-ups</p>
                  {d.outcome_assessment && (
                    <span className="ml-auto">
                      <TeamView view={d.outcome_assessment} />
                    </span>
                  )}
                </div>
                {reviews.length ? (
                  <ol className="relative mt-3 space-y-3 border-l border-line pl-4">
                    {reviews.map((f, i) => {
                      const o = OUTCOME[f.outcome_status] ?? { label: f.outcome_status, dot: "bg-muted", tag: "bg-chip text-ink" };
                      return (
                      <li key={f.followup_date} className="relative">
                        <span className={`absolute -left-[22px] top-1 h-3 w-3 rounded-full ring-2 ring-surface ${o.dot}`} aria-hidden />
                        <p className="t-caption flex items-center gap-2 text-muted">
                          {f.followup_date}
                          <span className={`rounded-full px-2 py-px font-semibold ${o.tag}`}>{o.label}</span>
                        </p>
                        <p className={`t-small mt-0.5 max-w-[52ch] ${i === reviews.length - 1 ? "text-ink" : "text-muted"}`}>{f.qualitative_feedback}</p>
                      </li>
                      );
                    })}
                  </ol>
                ) : (
                  <p className="t-small mt-2 max-w-[52ch] text-muted">{d.notes || "No follow-up recorded."}</p>
                )}
              </div>
            </div>

            <div className="overflow-x-auto border-t border-line px-5 py-2.5">
              <Reason d={d} />
            </div>
          </Card>
        );
      })}
      <Note>One team only · records are never overwritten · the assistant never judges whether an action worked</Note>
    </div>
  );
}
