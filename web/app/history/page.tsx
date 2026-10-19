"use client";

import { useState } from "react";
import { Card, Empty, Note, QPill, Ring, Tag } from "@/components/ui";
import { api, type History } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Past = History["past_decisions"][number];
const STATUS: Record<string, { label: string; tone: "green" | "fall" | "neutral" }> = {
  complete: { label: "Done", tone: "green" },
  in_progress: { label: "In progress", tone: "fall" },
};

/** The dataset's reason text usually reads "2025-Annual results: Qxx (…) was one of the items where the team was
 *  furthest below the organization average (team 3.08 vs organization 3.47, from 53 responses). …".
 *  That sentence is shown as a small comparison; any other wording is shown as written, in small text. */
const REASON = /^(\d{4})-Annual results: .*furthest below the organization average \(team ([\d.]+) vs organization ([\d.]+), from (\d+) responses\)/;

function Reason({ text }: { text: string }) {
  const m = REASON.exec(text);
  if (!m) return <span className="text-muted">{text}</span>;
  const [, yr, team, org, n] = m;
  const max = Math.max(Number(team), Number(org), 1);
  const bar = (label: string, v: string, color: string) => (
    <span className="flex items-center gap-1.5">
      <span className="w-[74px] text-muted">{label}</span>
      <span className="h-2 rounded-full" style={{ width: `${(Number(v) / max) * 80}px`, background: color }} aria-hidden />
      <span className="font-semibold tabular-nums">{v}</span>
    </span>
  );
  return (
    <span className="flex flex-wrap items-center gap-x-5 gap-y-1">
      <span className="text-muted">
        {yr} survey · furthest below the organization average · {n} responses
      </span>
      {bar("This team", team, "var(--flag-bar)")}
      {bar("Organization", org, "var(--muted)")}
    </span>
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
  const { state } = useTeam();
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
              <h2 className="text-[1.375rem] font-semibold">Cycle {c.cycle_number}</h2>
              {current ? <Tag tone="green">In progress</Tag> : <Tag>Closed</Tag>}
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
      {past.length === 0 && <Empty title="No earlier decisions for this item." />}
      {past.map((d) => {
        const status = d.action ? STATUS[d.action.status] : null;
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
                  <Tag tone={status?.tone ?? "neutral"}>{status?.label ?? d.action.status.replace("_", " ")}</Tag>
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
                  <span className="t-caption ml-auto text-muted">Team’s view: {d.outcome_assessment}</span>
                </div>
                {reviews.length ? (
                  <ol className="relative mt-2 space-y-3 border-l border-line pl-4">
                    {reviews.map((f, i) => (
                      <li key={f.followup_date} className="relative">
                        <span
                          className={`absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full ${i === reviews.length - 1 ? "bg-ink" : "border-2 border-muted bg-surface"}`}
                          aria-hidden
                        />
                        <p className="t-caption text-muted">
                          {f.followup_date} · {f.outcome_status}
                        </p>
                        <p className={`t-small max-w-[52ch] ${i === reviews.length - 1 ? "text-ink" : "text-muted"}`}>{f.qualitative_feedback}</p>
                      </li>
                    ))}
                  </ol>
                ) : (
                  <p className="t-small mt-2 max-w-[52ch] text-muted">{d.notes || "No follow-up recorded."}</p>
                )}
              </div>
            </div>

            <div className="t-caption flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-line px-5 py-2.5">
              <span className="font-semibold uppercase tracking-wide text-muted">Why chosen</span>
              <Reason text={d.summary} />
            </div>
          </Card>
        );
      })}
      <Note>One team only · records are never overwritten · the assistant never judges whether an action worked</Note>
    </div>
  );
}
