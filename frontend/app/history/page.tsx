"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAction } from "@/components/useAction";
import { StatusDonut } from "@/components/charts";
import { TeamScore } from "@/components/TeamScore";
import { Button, Card, Empty, InfoTip, NowDot, QPill, Tag, TextLink } from "@/components/ui";
import { api, type History } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Past = History["past_decisions"][number];
type Cycle = History["cycles"][number];


function Stage({ title, date, hint, children }: { title: string; date?: string | null; hint?: string; children: React.ReactNode }) {
  return (
    <div className="min-w-0 flex-1 rounded-lg border border-line p-4" title={hint}>
      <p className="t-small flex items-center justify-between gap-2 font-semibold text-ink">
        {title}
        {date && <span className="font-normal">{date}</span>}
      </p>
      <div className="mt-2">{children}</div>
    </div>
  );
}

/** Each part of the page gets its own coloured mark, a short title and its one key figure on the right, so the
 *  parts look different and the eye knows where to land in each (user 2026-11-24). */
function SectionHead({ mark, tone, title, figure, aside }: { mark: string; tone: string; title: string; figure?: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <div className="mb-3 flex flex-wrap items-center gap-3">
      <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-lg font-bold ${tone}`} aria-hidden>
        {mark}
      </span>
      <h2 className="t-section">{title}</h2>
      {aside}
      {figure && <span className="ml-auto">{figure}</span>}
    </div>
  );
}

function FlowArrow() {
  return (
    <svg aria-hidden width="16" height="16" viewBox="0 0 16 16" className="hidden shrink-0 self-center text-muted md:block">
      <path d="M2 8h10M9 4.5L12.5 8 9 11.5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/** The cycle's name, with its number beside it, and Rename. An empty name goes back to the one code builds. */
function CycleTitle({ c }: { c: Cycle }) {
  const { teamId, refresh } = useTeam();
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [label, setLabel] = useState<string | null>(null);
  const save = async () => {
    const r = await api.renameCycle(teamId, c.cycle_id, draft).catch(() => null);
    if (r) {
      setLabel(r.label);
      setEditing(false);
      await refresh();
    }
  };
  if (editing)
    return (
      <form
        className="flex flex-wrap items-center gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          save();
        }}
      >
        <input autoFocus value={draft} maxLength={60} onChange={(e) => setDraft(e.target.value)} placeholder={c.label} aria-label="Cycle name" className="min-h-10 w-72 px-3 font-semibold" />
        <button type="submit" className="press t-small min-h-9 cursor-pointer rounded-lg border border-action px-3 font-semibold text-action hover:bg-tint">
          Save
        </button>
        <button type="button" onClick={() => setEditing(false)} className="t-small cursor-pointer text-muted underline hover:text-ink">
          Cancel
        </button>
      </form>
    );
  return (
    <span className="flex flex-wrap items-baseline gap-2">
      <h2 className="t-section">{label ?? c.label}</h2>
      <span className="t-small text-muted">Cycle {c.cycle_number}</span>
      <button
        type="button"
        onClick={() => {
          setDraft(c.name ?? "");
          setEditing(true);
        }}
        className="t-small min-h-8 cursor-pointer rounded px-2 font-semibold text-action hover:bg-tint hover:underline"
      >
        Rename
      </button>
    </span>
  );
}

// a closed cycle: where the commitment stands now, with what happened after it ended (#107)
const now = (x: { status: string; tracked: string; at_close?: string }) => (x.at_close === undefined ? x.status : x.tracked);

/** A cycle at a glance: meeting -> commitments -> review -> decision, as pills, dots and a ring. The words of the
 *  record (key points, quotes, summary) open on request. */
function CycleFlow({ c }: { c: Cycle }) {
  const [open, setOpen] = useState(false);
  const items = c.commitments ?? [];
  const hasWords = Boolean(c.meeting?.key_points?.length || c.meeting?.quotes?.length || c.meeting?.questions?.length || c.review?.summary_text);
  if (!c.meeting) return null; // the row above already says "Not recorded yet"
  return (
    <div className="border-t border-line px-6 py-4">
      <div className="flex flex-col gap-2 md:flex-row">
        <Stage title="Meeting" date={c.meeting.meeting_date} hint={`${c.meeting.key_points?.length ?? 0} key points · ${c.meeting.quotes?.length ?? 0} quotes${c.meeting.questions?.length ? ` · ${c.meeting.questions.filter((q) => q.asked).length} of ${c.meeting.questions.length} questions asked` : ""}`}>
          <div className="flex flex-wrap gap-1.5">
            {(c.meeting.focus_items ?? []).map((id) => (
              <QPill key={id} id={id} size="sm" />
            ))}
          </div>

        </Stage>
        <FlowArrow />
        <Stage title="Commitments">
          {/* how many in each status, in words (user 2026-11-24: dots alone were unclear); each commitment's words on hover */}
          <div className="flex flex-col items-start gap-1.5" title={items.map((x) => `${x.item_id} · ${x.text}`).join("\n")}>
            {(
              [
                ["done", "done", "bg-brand text-white"],
                ["in_progress", "in progress", "bg-fall-bg text-fall"],
                ["not_started", "not started", "bg-chip text-ink"],
              ] as const
            )
              .filter(([k]) => items.some((x) => now(x) === k))
              .map(([k, word, cls]) => (
                <span key={k} className={`t-small rounded-full px-2.5 py-0.5 font-semibold ${cls}`}>
                  {items.filter((x) => now(x) === k).length} {word}
                </span>
              ))}
          </div>
        </Stage>
        <FlowArrow />
        <Stage title="Review" date={c.review?.held_date}>
          {c.review ? (
            <dl className="t-caption space-y-1.5">
              {[
                ["Did we do it?", c.review.answer_did_we_do_it],
                ["Did it help?", c.review.answer_did_it_help],
              ].map(([q, a]) => (
                <div key={q} className="flex items-center justify-between gap-2">
                  <dt className="text-muted">{q}</dt>
                  <dd><TeamScore text={a} /></dd>
                </div>
              ))}
            </dl>
          ) : (
            <p className="t-caption text-muted">Not yet</p>
          )}
        </Stage>
        {c.decision?.choice && (
          <>
            <FlowArrow />
            <Stage title="Decision">
              {/* the end of the story, as a coloured chip: finished green, keep going / change the plan amber */}
              <span
                className={`inline-flex rounded-full px-3 py-1 text-[1.0625rem] font-semibold ${c.decision.choice === "new_focus" ? "bg-brand text-white" : "bg-fall-bg text-fall"}`}
              >
                {{ new_focus: "✓ Finished", keep_going: "↻ Keep going", adjust_plan: "✎ Change the plan" }[c.decision.choice] ?? c.decision.choice.replace("_", " ")}
              </span>
            </Stage>
          </>
        )}
      </div>
      {hasWords && (
        <>
          <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="t-small mt-3 cursor-pointer font-semibold text-action hover:underline">
            {open ? "Hide the record’s words" : "Read the record’s words"}
          </button>
          {open && (
            <div className="t-small mt-2 grid gap-4 md:grid-cols-2">
              <div>
                <ul className="list-disc space-y-1 pl-5">
                  {(c.meeting.key_points ?? []).map((k) => (
                    <li key={k}>{k}</li>
                  ))}
                </ul>
                {!!c.meeting.questions?.length && (
                  <ul className="mt-3 space-y-1">
                    {c.meeting.questions.map((q) => (
                      <li key={q.text} className={q.asked ? "" : "text-muted"}>
                        <span aria-hidden>{q.asked ? "✓ " : "– "}</span>
                        {q.text}
                        {!q.asked && <span className="sr-only"> (not asked)</span>}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <div className="space-y-1">
                {(c.meeting.quotes ?? []).map((q) => (
                  <p key={q.text} className="voice border-l-2 border-line pl-3 text-muted">
                    {q.text}
                  </p>
                ))}
                {c.review?.summary_text && <p className="mt-2 rounded-lg bg-soft p-3">{c.review.summary_text}</p>}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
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
  { key: "neutral", label: "Neutral", icon: "●", on: "bg-fall-bg text-fall" },
  { key: "positive", label: "Positive", icon: "▲", on: "bg-rise-bg text-rise" },
];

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
        <span className="t-caption mr-3 font-semibold">Why chosen</span>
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
          <td className="t-caption pr-4 font-semibold text-muted">Why chosen</td>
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

function EditRecords({ stage, editing }: { stage: number; editing: boolean }) {
  const router = useRouter();
  const { run, pending, feedback } = useAction();
  const edit = async (action: string, page: string) => {
    if ((await run(action))?.ok) router.push(page);
  };
  if (editing || stage < 4) return null;
  return (
    <div className="flex flex-wrap items-center gap-3 border-t border-line px-6 py-4">
      <span className="t-small text-muted">Something wrong in this record?</span>
      <Button variant="secondary" busy={pending === "edit_meeting"} busyLabel="Opening…" onClick={() => edit("edit_meeting", "/meeting")}>
        Edit the meeting record
      </Button>
      {stage === 6 && (
        <Button variant="secondary" busy={pending === "edit_review"} busyLabel="Opening…" onClick={() => edit("edit_review", "/review")}>
          Edit the review
        </Button>
      )}
      {feedback}
    </div>
  );
}

export default function HistoryPage() {
  const { state, m } = useTeam();
  const history = useData(api.history);
  const results = useData(api.results);
  const scores = useData(api.scores);
  // the item's mean in the newest survey up to a date (the decision's), from the score record
  const scoreAt = (id: string, date: string) =>
    [...(scores?.years ?? [])].reverse().find((y) => !y.hidden && Number(y.survey_id.slice(0, 4)) <= Number(date.slice(0, 4)) && y.items[id]?.mean)?.items[id]?.mean;
  const labels = Object.fromEntries((results?.items ?? []).map((i) => [i.item_id, i.label]));
  const [item, setItem] = useState("all");
  const [scope, setScope] = useState<string | null>(null); // Action tracking: "all", "c<cycle_id>" or "earlier"
  const jump = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

  if (!history) return null;
  const past = history.past_decisions.filter((d) => item === "all" || d.issue_focus === item);
  const items = [...new Set(history.past_decisions.map((d) => d.issue_focus))].sort();
  // A cycle shows here once it has a confirmed record; a new, empty cycle has nothing to look back on yet
  const cycles = history.cycles.filter((c) => c.records.length > 0);
  // A confirmed current review is authoritative for its cycle. Before confirmation,
  // retain the seeded historical records and label them as historical.
  // Action tracking scope (ENV-01): every cycle of this app (default), one cycle, or the team's earlier records. Each
  // commitment counts once, with the status views.history gives it (live for the current cycle, at review when closed).
  const earlier = history.past_decisions
    .filter((d) => d.action)
    .map((d) => ({
      item_id: d.issue_focus,
      status: d.action?.status === "complete" ? "done" : d.action?.status === "planned" ? "not_started" : (d.action?.status ?? ""),
    }));
  const ofCycle = (c: (typeof cycles)[number]) => (c.commitments ?? []).map((x) => ({ item_id: x.item_id, status: x.tracked }));
  const appActions = cycles.flatMap(ofCycle);
  const scopeKey = scope ?? (appActions.length ? "all" : "earlier");
  const scoped = cycles.find((c) => `c${c.cycle_id}` === scopeKey);
  const tracking = scopeKey === "earlier" ? earlier : scoped ? ofCycle(scoped) : appActions;
  const scopeLabel =
    scopeKey === "earlier"
      ? "Earlier records"
      : scoped
        ? `${scoped.label} · ${scoped.status === "active" ? "live status from Track actions" : scoped.commitments?.some((x) => x.updated_on) ? "with later updates" : scoped.tracked_as === "at_review" ? "as confirmed at its review" : "status when it closed"}`
        : "All cycles in this app · the current cycle live, closed cycles as confirmed at their review";
  const done = tracking.filter((a) => a.status === "done").length;
  const inProgress = tracking.filter((a) => a.status === "in_progress").length;
  const notStarted = tracking.length - done - inProgress;
  // Which Q12 items each status covers, e.g. "Q07 ×2, Q06"
  const itemsWith = (match: (s: string) => boolean) => {
    const ids = tracking.filter((action) => match(action.status ?? "")).map((action) => action.item_id);
    return [...new Set(ids)]
      .map((id) => {
        const n = ids.filter((x) => x === id).length;
        return n > 1 ? `${id} ×${n}` : id;
      })
      .join(", ");
  };

  return (
    <div className="mx-auto w-full max-w-[1040px] space-y-6 pb-12">
      <header className="flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1">
          <h1 className="t-title">Decision history</h1>
          {/* how to read the page, as a path (user 2026-11-24): each cycle card follows the same order */}
          <ol className="mt-3 flex flex-wrap items-center gap-2" aria-label="How to read this page">
            {[
              ["Chose", "the items"],
              ["Did", "the commitments"],
              ["Heard", "the review"],
              ["Decided", "what next"],
            ].map(([head, sub], i) => (
              <li key={head} className="flex items-center gap-2">
                {i > 0 && <span aria-hidden className="text-muted">→</span>}
                <span className="inline-flex items-baseline gap-1.5 rounded-full bg-tint px-3 py-1">
                  <span className="font-semibold text-action">{head}</span>
                  <span className="t-small">{sub}</span>
                </span>
              </li>
            ))}
            <li className="ml-1">
              <TextLink href="/summary">Summary to share</TextLink>
            </li>
          </ol>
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

      {/* UX review item 11: lead with what the team promised and whether it got done */}


      {/* Jump to: stays at the top while scrolling (restored at the owner's request, 2026-11-24) */}
      <Card className="sticky top-2 z-10 flex flex-wrap items-center gap-2 px-5 py-3">
        <span className="t-small mr-1 font-semibold">Jump to</span>
        {cycles.map((c) => (
          <button
            key={c.cycle_id}
            type="button"
            title={c.label}
            onClick={() => jump(`cycle-${c.cycle_number}`)}
            className={`press inline-flex cursor-pointer items-center gap-2 rounded-full px-4 py-1.5 font-semibold ${c.status === "active" ? "bg-brand text-white" : "border border-line hover:bg-soft"}`}
          >
            <span className="max-w-[16rem] truncate">{c.label}</span>
            {c.status === "active" && <NowDot label="Current cycle" light />}
          </button>
        ))}
        {past.slice(0, 4).map((d) => (
          <button
            key={d.decision_id}
            type="button"
            onClick={() => jump(`past-${d.decision_id}`)}
            className="press inline-flex cursor-pointer items-center gap-2 rounded-full border border-line px-4 py-1.5 hover:bg-soft"
          >
            <span className="font-semibold">{d.issue_focus}</span>
            <span className="t-small">{d.decision_date.slice(0, 7)}</span>
          </button>
        ))}
      </Card>

      {/* what the record says, grouped by the team's view at the time (the original records; never judged by the AI) */}
      {(() => {
        const groups = [
          { key: "positive", head: "▲ Helped", cls: "border-rise-bar bg-rise-bg/60", text: "text-rise" },
          { key: "neutral", head: "● No clear change", cls: "border-fall-bar bg-fall-bg/60", text: "text-fall" },
          { key: "negative", head: "▼ Didn't help", cls: "border-flag-bar bg-flag-bg/60", text: "text-flag" },
        ]
          .map((g) => ({ ...g, list: history.past_decisions.filter((d) => d.outcome_assessment === g.key) }))
          .filter((g) => g.list.length);
        if (!groups.length) return null;
        return (
          <section aria-label="What we learned before" className="flex flex-wrap items-center gap-2 rounded-xl border border-line bg-surface px-4 py-2.5">
            <span className="mr-1 flex items-center gap-2 font-semibold">
              <span className="flex h-6 w-6 items-center justify-center rounded-md bg-ink text-sm text-white" aria-hidden>
                ★
              </span>
              Learned before
            </span>
            {/* one coloured chip per outcome with its items; the action itself on hover, a click jumps to its card */}
            {groups.map((g) => (
              <span key={g.key} className={`inline-flex items-center gap-1.5 rounded-full border-l-4 py-1 pl-2.5 pr-1.5 ${g.cls}`}>
                <span className={`font-semibold ${g.text}`}>{g.head}</span>
                {g.list.map((d) => (
                  <button key={d.decision_id} type="button" title={d.intervention} onClick={() => jump(`past-${d.decision_id}`)} className="cursor-pointer">
                    <QPill id={d.issue_focus} size="sm" />
                  </button>
                ))}
              </span>
            ))}
          </section>
        );
      })()}


      {/* Action tracking: the headline number, one bar, three chips (user 2026-11-24: the donut and list said it twice) */}
      <Card className="p-6">
        <SectionHead
          mark="✓"
          tone="bg-brand text-white"
          title="Promises kept"
          aside={<InfoTip text={`Counted by status, not whether it worked. ${scopeLabel}.`} />}
          figure={
            <span className="flex items-baseline gap-1.5">
              <span className={`text-[2.5rem] font-bold leading-none ${tracking.length && done === tracking.length ? "text-rise" : done * 2 < tracking.length ? "text-flag" : "text-fall"}`}>{done}</span>
              <span className="text-[1.25rem] font-semibold">/ {tracking.length} done</span>
            </span>
          }
        />
        <div className="mb-3 flex flex-wrap gap-2" role="radiogroup" aria-label="Which actions to count">
          {[
            ...(appActions.length ? [{ key: "all", name: "All cycles" }] : []),
            ...cycles.filter((c) => c.commitments?.length).map((c) => ({ key: `c${c.cycle_id}`, name: `Cycle ${c.cycle_number}` })),
            ...(earlier.length ? [{ key: "earlier", name: "Earlier records" }] : []),
          ].map((o) => (
            <button
              key={o.key}
              type="button"
              role="radio"
              aria-checked={scopeKey === o.key}
              onClick={() => setScope(o.key)}
              className={`press t-small cursor-pointer rounded-full px-3 py-1 font-semibold ${scopeKey === o.key ? "bg-ink text-white" : "border border-line hover:bg-soft"}`}
            >
              {o.name}
            </button>
          ))}
        </div>
        {/* the donut the owner prefers (2026-11-24), with what each status covers */}
        <StatusDonut
          label={scopeLabel}
          segments={[
            { label: "Done", count: done, color: "var(--brand)", note: itemsWith((st) => st === "done") || "finished" },
            { label: "In progress", count: inProgress, color: "var(--fall-bar)", dark: true, note: itemsWith((st) => st === "in_progress") || "started" },
            { label: "Not started", count: notStarted, color: "#a3a5a3", dark: true, note: itemsWith((st) => st === "not_started") || "planned" },
          ]}
        />
      </Card>


      {/* This app's cycles */}
      {cycles.length > 0 && <SectionHead mark="↻" tone="bg-tint text-action" title="Cycles in this app" />}
      {cycles.map((c) => {
        const current = c.status === "active";
        return (
          <Card key={c.cycle_id} id={`cycle-${c.cycle_number}`} current={current} className="scroll-mt-24 overflow-hidden">
            <div className="flex flex-wrap items-center gap-3 p-6">
              <CycleTitle c={c} />
              {current ? (
                <Tag tone="green">{(state?.cycles.length ?? 1) > 1 ? (c.cycle_id === state?.cycle.cycle_id ? "Active · working on" : "Active") : "Current cycle"}</Tag>
              ) : (
                <Tag>Closed</Tag>
              )}
              <span className="t-small">
                {c.started_on}
                {c.closed_on && ` → ${c.closed_on}`}
              </span>
              <span className="t-small rounded-full bg-tint px-2.5 py-0.5 font-semibold text-action">Goal: {c.goals.find((g) => !g.replaced_on)?.label ?? "not set"}</span>
              {(() => {
                const all = c.commitments ?? [];
                const fin = all.filter((x) => now(x) === "done").length;
                return all.length ? (
                  <span className="ml-auto flex items-baseline gap-1">
                    <span className={`text-[1.75rem] font-bold leading-none ${fin === all.length ? "text-rise" : fin * 2 < all.length ? "text-flag" : "text-fall"}`}>{fin}</span>
                    <span className="font-semibold">/ {all.length} done</span>
                  </span>
                ) : null;
              })()}
            </div>
            <CycleFlow c={c} />
            {!current && (c.commitments ?? []).length > 0 && (
              <p className="border-t border-line px-6 py-3">
                <TextLink href={`/done?cycle=${c.cycle_id}`}>
                  {(c.commitments ?? []).some((x) => x.can_update && x.tracked !== "done") ? "Update the unfinished ones" : "See the result"}
                </TextLink>
              </p>
            )}
            {c.cycle_id === state?.cycle.cycle_id && <EditRecords stage={state.cycle.stage} editing={state.cycle.reopened_from != null} />}
          </Card>
        );
      })}

      {/* Earlier decisions from the team's records */}
      <div className="!mt-10">
        <SectionHead mark="▤" tone="bg-chip text-ink" title="Earlier decisions" aside={<InfoTip text={m("ORG_AVERAGE_NOTE")} />} figure={<span className="t-small font-semibold">{past.length} records</span>} />
      </div>
      {past.length === 0 && <Empty title="No earlier decisions for this item." />}
      {past.map((d) => {
        const reviews = d.followups ?? [];
        return (
          <Card
            key={d.decision_id}
            id={`past-${d.decision_id}`}
            className="scroll-mt-24 overflow-hidden"
          >
            {/* Header: the team's view first (coloured edge and chip), then which item, when, and the action's status */}
            <div
              className="flex flex-wrap items-center gap-x-2 gap-y-1 border-b border-line bg-soft px-5 py-3"
              style={{ boxShadow: `inset 6px 0 0 ${{ positive: "var(--rise-bar)", neutral: "var(--fall-bar)", negative: "var(--flag-bar)" }[d.outcome_assessment ?? ""] ?? "var(--line)"}` }}
            >
              <QPill id={d.issue_focus} />
              <span className="font-semibold">{labels[d.issue_focus] ?? ""}</span>
              <span className="t-small">{d.decision_date.slice(0, 7)}</span>
              <span className="ml-auto flex flex-wrap items-center gap-2">
                {d.outcome_assessment && (() => {
                  const v = VIEWS.find((x) => x.key === d.outcome_assessment);
                  const word = { positive: "Helped", neutral: "No clear change", negative: "Didn't help" }[d.outcome_assessment] ?? d.outcome_assessment;
                  return (
                    <span title="The team's view at the time (the original record)" className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-semibold ${v?.on ?? "bg-chip"}`}>
                      <span aria-hidden>{v?.icon}</span>
                      {word}
                    </span>
                  );
                })()}
                {d.action && <StatusPill status={d.action.status} />}
              </span>
            </div>

            <div className="grid md:grid-cols-[1.2fr_1fr]">
              {/* Left: the action itself, the one thing to read first */}
              <div className="border-line p-5 md:border-r">
                <p className="t-section max-w-[46ch] leading-snug">{d.intervention}</p>
                {d.action && (
                  <p className="t-small mt-2 text-muted">
                    {d.action.owner} · due {d.action.due_date}
                  </p>
                )}
              </div>

              {/* Right: what the team said at each follow-up, newest last, as a short timeline */}
              <div className="p-5">
                {reviews.length ? (
                  <ol className="relative space-y-3 border-l border-line pl-4">
                    {reviews.slice(-1).map((f, i) => {
                      const o = OUTCOME[f.outcome_status] ?? { label: f.outcome_status, dot: "bg-muted", tag: "bg-chip text-ink" };
                      return (
                        <li key={f.followup_date} className="relative">
                          <span className={`absolute -left-[22px] top-1 h-3 w-3 rounded-full ring-2 ring-surface ${o.dot}`} aria-hidden />
                          <p className="t-caption flex items-center gap-2 text-muted">
                            {f.followup_date}
                            <span className={`rounded-full px-2 py-px font-semibold ${o.tag}`}>{o.label}</span>
                          </p>
                          <p className={`t-small mt-0.5 max-w-[52ch] ${i === 0 ? "text-ink" : "text-muted"}`}>{f.qualitative_feedback}</p>
                        </li>
                      );
                    })}
                  </ol>
                ) : (
                  <p className="t-small mt-2 max-w-[52ch] text-muted">{d.notes || "No follow-up recorded."}</p>
                )}
              </div>
            </div>

            {/* what to take from it now (user 2026-11-24): the item's score then and now, a fixed lesson for the outcome
                (code text, not AI), and whether this cycle works on the same item */}
            {(() => {
              const now = results?.items?.find((i) => i.item_id === d.issue_focus);
              const then = d.reason?.team ?? scoreAt(d.issue_focus, d.decision_date);
              const delta = now && then ? Number(now.mean) - Number(then) : null;
              const lesson = {
                positive: `Worth reusing if ${d.issue_focus} comes up again.`,
                neutral: "Change the approach before trying it again.",
                negative: "Don't repeat it as is; ask the team what went wrong.",
              }[d.outcome_assessment ?? ""];
              const again = (results?.cards ?? []).some((c) => c.item_id === d.issue_focus);
              if (!lesson && delta === null && !again) return null;
              return (
                <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-line bg-tint/40 px-5 py-3">
                  {delta !== null && (
                    <span className="flex items-center gap-2">
                      <span className="t-small font-semibold">{d.issue_focus} score</span>
                      <span>{then}</span>
                      <span aria-hidden>→</span>
                      <span className="font-bold">{now!.mean}</span>
                      <span className={`t-small rounded-full px-2 py-0.5 font-semibold ${delta > 0 ? "bg-rise-bg text-rise" : delta < 0 ? "bg-flag-bg text-flag" : "bg-fall-bg text-fall"}`}>
                        {delta > 0 ? "▲" : delta < 0 ? "▼" : "■"} {Math.abs(delta).toFixed(2)} since then
                      </span>
                    </span>
                  )}
                  {lesson && <span className="font-semibold">→ {lesson}</span>}
                  {again && <span className="t-small rounded-full bg-ink px-2.5 py-0.5 font-semibold text-white">{d.issue_focus} is in this cycle too</span>}
                </div>
              );
            })()}
            {/* earlier follow-ups and why it was chosen, folded: the card leads with what happened */}
            <details className="border-t border-line px-5 py-2.5">
              <summary className="t-small cursor-pointer font-semibold text-action">
                Why it was chosen{reviews.length > 1 ? ` · ${reviews.length - 1} earlier follow-up${reviews.length > 2 ? "s" : ""}` : ""}
              </summary>
              <div className="mt-2 overflow-x-auto">
                <Reason d={d} />
              </div>
              {reviews.length > 1 && (
                <ol className="mt-3 space-y-1.5">
                  {reviews.slice(0, -1).map((f) => (
                    <li key={f.followup_date} className="t-small">
                      <span className="font-semibold">{f.followup_date}</span> · {f.qualitative_feedback}
                    </li>
                  ))}
                </ol>
              )}
            </details>
          </Card>
        );
      })}
    </div>
  );
}
