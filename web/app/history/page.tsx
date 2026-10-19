"use client";

import { useEffect, useState } from "react";
import { Card, Empty, Note, QPill, Ring, Tag } from "@/components/ui";
import { api, type History } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Past = History["past_decisions"][number];
const STATUS: Record<string, { label: string; tone: "green" | "fall" | "neutral" }> = {
  complete: { label: "Done", tone: "green" },
  in_progress: { label: "In progress", tone: "fall" },
};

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
  const W = 960, L = 40, R = 40;
  const x = (d: string | number) => L + ((Number(typeof d === "string" ? t(d) : d) - start.getTime()) / (end.getTime() - start.getTime())) * (W - L - R);
  const months: Date[] = [];
  for (const m = new Date(start); m <= end; m.setMonth(m.getMonth() + 1)) months.push(new Date(m));
  const step = Math.ceil(months.length / 8);
  const lanes = [...past].reverse();
  const H = 70 + lanes.length * 30 + (cycles.length ? 30 : 0);
  const axisY = H - 34;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full min-w-[640px]" role="img" aria-label="Timeline of decisions, reviews and cycles">
      <line x1={L} x2={W - R} y1={axisY} y2={axisY} stroke="var(--line)" />
      {months.map((m, i) =>
        i % step === 0 ? (
          <g key={m.toISOString()}>
            <line x1={x(m.getTime())} x2={x(m.getTime())} y1={axisY - 4} y2={axisY + 4} stroke="var(--line)" />
            <text x={x(m.getTime())} y={axisY + 20} textAnchor="middle" className="fill-[var(--muted)] text-[12px]">
              {m.toLocaleString("en", { month: "short" })} {m.getFullYear()}
            </text>
          </g>
        ) : null,
      )}
      {lanes.map((d, i) => {
        const y = 20 + i * 30;
        const endD = d.followups?.length ? d.followups[d.followups.length - 1].followup_date : d.decision_date;
        return (
          <g key={d.decision_id} className="cursor-pointer" onClick={() => onJump(`past-${d.decision_id}`)}>
            <rect x={x(d.decision_date)} y={y} width={Math.max(x(endD) - x(d.decision_date), 8)} height="20" rx="4" fill="var(--soft)" stroke="var(--line)" />
            <text x={x(d.decision_date) + 6} y={y + 14} className="fill-[var(--ink)] text-[12px] font-semibold">
              {d.issue_focus} · {d.decision_date.slice(0, 7)}
            </text>
            <circle cx={x(d.decision_date)} cy={axisY} r="5" fill="var(--ink)" />
            {d.followups?.map((f) => (
              <path key={f.followup_date} d={`M${x(f.followup_date)},${axisY - 6} l6,6 l-6,6 l-6,-6z`} fill="var(--ink)" />
            ))}
          </g>
        );
      })}
      {cycles.map((c) => {
        const y = 20 + lanes.length * 30;
        const endX = nextReview ? x(nextReview) : x(today) + 30;
        return (
          <g key={c.cycle_id} className="cursor-pointer" onClick={() => onJump(`cycle-${c.cycle_number}`)}>
            <rect x={x(c.started_on)} y={y} width={Math.max(endX - x(c.started_on), 30)} height="20" rx="4" fill="var(--tint)" stroke="var(--brand)" />
            <text x={x(c.started_on) - 6} y={y + 14} textAnchor="end" className="fill-[var(--action)] text-[12px] font-semibold">
              Cycle {c.cycle_number}
            </text>
          </g>
        );
      })}
      {nextReview && <path d={`M${x(nextReview)},${axisY - 7} l7,7 l-7,7 l-7,-7z`} fill="var(--surface)" stroke="var(--action)" strokeWidth="2" />}
      <line x1={x(today)} x2={x(today)} y1={6} y2={axisY} stroke="var(--ink)" strokeDasharray="2 3" />
      <text x={x(today) + 4} y={12} className="fill-[var(--ink)] text-[12px]">Today</text>
    </svg>
  );
}

/** Decision history: this app's cycles, then the team's earlier decisions as they were written. Read-only in Demo 0. */
export default function HistoryPage() {
  const { state } = useTeam();
  const history = useData(api.history);
  const [item, setItem] = useState("all");
  const jump = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

  // [ and ] move between cycle cards (ignored while typing in a field)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!history || (e.key !== "[" && e.key !== "]")) return;
      const el = e.target as HTMLElement;
      if (el.closest("input, textarea, select, [contenteditable]")) return;
      const ids = [...history.cycles.map((c) => `cycle-${c.cycle_number}`), ...history.past_decisions.map((d) => `past-${d.decision_id}`)];
      const tops = ids.map((id) => document.getElementById(id)?.getBoundingClientRect().top ?? 0);
      const here = tops.findIndex((t) => t > 10);
      const i = here === -1 ? ids.length : here;
      const target = e.key === "]" ? ids[Math.min(ids.length - 1, i)] : ids[Math.max(0, i - 2)];
      if (target) jump(target);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [history]);

  if (!history) return null;
  const past = history.past_decisions.filter((d) => item === "all" || d.issue_focus === item);
  const items = [...new Set(history.past_decisions.map((d) => d.issue_focus))].sort();
  const actions = history.past_decisions.map((d) => d.action).filter(Boolean) as NonNullable<Past["action"]>[];
  const done = actions.filter((a) => a.status === "complete").length;
  const inProgress = actions.filter((a) => a.status === "in_progress").length;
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
        <span className="t-small ml-auto hidden items-center gap-1 text-muted md:flex">
          Keys: <kbd className="rounded border border-line px-1.5">[</kbd> <kbd className="rounded border border-line px-1.5">]</kbd> previous / next
        </span>
      </Card>

      {/* Summary tiles */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-5">
          <p className="t-small text-muted">Cycles in this app</p>
          <p className="t-figure mt-1">{history.cycles.length}</p>
          <p className="t-small mt-1 text-muted">
            {history.cycles.filter((c) => c.status !== "active").length} closed, {active ? 1 : 0} in progress
          </p>
        </Card>
        <Card className="p-5">
          <p className="t-small text-muted">Q12 items worked on before</p>
          <p className="mt-2 flex flex-wrap gap-1.5">
            {items.length ? items.map((i) => <QPill key={i} id={i} />) : <span className="text-muted">None recorded</span>}
          </p>
          {repeated.length > 0 && <p className="t-small mt-2 text-muted">{repeated.join(", ")} more than once</p>}
        </Card>
        <Card className="flex items-center gap-4 p-5">
          <Ring done={done} partly={inProgress} total={actions.length} size={64} />
          <div>
            <p className="t-small text-muted">Earlier actions</p>
            <p className="text-[1.25rem] font-semibold">
              {done} of {actions.length} done
            </p>
            <p className="t-small text-muted">{inProgress} in progress</p>
          </div>
        </Card>
        <Card className="p-5">
          <p className="t-small text-muted">Follow-up reviews</p>
          <p className="t-figure mt-1">{reviews}</p>
          <p className="t-small mt-1 text-muted">{active?.next_review_date ? `Next one due ${active.next_review_date}` : "Next one is set with the meeting record"}</p>
        </Card>
      </div>
      <Note className="!mt-2">The ring counts actions only. It shows what was done, not whether it worked.</Note>

      {/* Timeline */}
      <Card className="p-6">
        <h2 className="t-section">
          Timeline <span className="t-small font-normal text-muted">· click a band to jump to it</span>
        </h2>
        <div className="mt-4 overflow-x-auto">
          <Timeline past={past} cycles={history.cycles} today={state?.demo_today ?? ""} nextReview={active?.next_review_date ?? null} onJump={jump} />
        </div>
        <p className="t-small mt-2 flex flex-wrap gap-x-5 text-muted">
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
              <h2 className="text-[1.375rem] font-semibold">Cycle {c.cycle_number}</h2>
              {current ? <Tag tone="green">In progress</Tag> : <Tag>Closed</Tag>}
              <span className="t-small text-muted">Started {c.started_on}</span>
            </div>
            <div className="grid border-t border-line md:grid-cols-3">
              <div className="border-line p-5 md:border-r">
                <p className="t-small text-muted">Business goal</p>
                <p className="font-semibold">{c.goals.length ? c.goals.map((g) => g.label + (g.replaced_on ? " (replaced)" : "")).join(", ") : "Not set yet"}</p>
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
            <div className="t-small border-t border-line px-6 py-4 text-muted">Commitments, reviews and record versions appear here once the meeting record is confirmed.</div>
          </Card>
        );
      })}

      {/* Earlier decisions from the team's records */}
      <h2 className="t-section !mt-10">Earlier decisions</h2>
      {past.length === 0 && <Empty title="No earlier decisions for this item." />}
      {past.map((d) => (
        <Card key={d.decision_id} id={`past-${d.decision_id}`} className="scroll-mt-24 overflow-hidden">
          <div className="flex flex-wrap items-start gap-3 p-6">
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <QPill id={d.issue_focus} />
                <span className="font-semibold">{d.decision_date}</span>
                <Tag>Team’s assessment: {d.outcome_assessment}</Tag>
              </div>
              <p className="voice mt-3 border-l-2 border-ink pl-3 text-[1.0625rem] leading-snug">{d.summary}</p>
            </div>
            {d.action && (
              <div className="text-right">
                <Tag tone={STATUS[d.action.status]?.tone ?? "neutral"}>{STATUS[d.action.status]?.label ?? d.action.status.replace("_", " ")}</Tag>
              </div>
            )}
          </div>
          <div className="grid border-t border-line md:grid-cols-2">
            <div className="border-line p-5 md:border-r">
              <p className="t-small text-muted">What they tried</p>
              <p>{d.intervention}</p>
              {d.action && (
                <p className="t-small mt-2 text-muted">
                  Owned by {d.action.owner.toLowerCase()}, due {d.action.due_date}.
                </p>
              )}
            </div>
            <div className="p-5">
              <p className="t-small text-muted">Notes</p>
              <p>{d.notes}</p>
            </div>
          </div>
          {d.followups && d.followups.length > 0 && (
            <details className="border-t border-line">
              <summary className="flex items-center gap-2 px-6 py-3.5 font-semibold">
                <svg className="chev shrink-0 text-muted transition-transform" width="12" height="12" viewBox="0 0 12 12" aria-hidden>
                  <path d="M4 2l4 4-4 4" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                Follow-up reviews ({d.followups.length})
              </summary>
              <ul className="space-y-2 px-6 pb-4">
                {d.followups.map((f) => (
                  <li key={f.followup_date} className="t-small">
                    <span className="font-semibold">{f.followup_date}</span> <span className="text-muted">{f.qualitative_feedback}</span>
                  </li>
                ))}
              </ul>
            </details>
          )}
        </Card>
      ))}
      <Note>One team only. Confirmed records are never overwritten; edits are kept as versions. The assistant can read this history to suggest questions, but it never judges whether an action worked.</Note>
    </div>
  );
}
