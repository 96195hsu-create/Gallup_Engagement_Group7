"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAction } from "@/components/useAction";
import { StatusDonut } from "@/components/charts";
import { Button, Card, Empty, Note, QPill, Tag, TextLink } from "@/components/ui";
import { api, type History } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Past = History["past_decisions"][number];
type Cycle = History["cycles"][number];

const ANSWER_TONE: Record<string, string> = { Yes: "bg-rise-bg text-rise", Partially: "bg-fall-bg text-fall", No: "bg-flag-bg text-flag" };
const DOT: Record<string, string> = { done: "bg-brand", in_progress: "bg-fall-bar", not_started: "bg-chip" };
const firstWord = (text?: string) => (text ?? "").split(".")[0];

function Stage({ title, date, children }: { title: string; date?: string | null; children: React.ReactNode }) {
  return (
    <div className="min-w-0 flex-1 rounded-lg border border-line p-4">
      <p className="t-small flex items-center justify-between gap-2 font-semibold text-muted">
        {title}
        {date && <span className="font-normal">{date}</span>}
      </p>
      <div className="mt-2">{children}</div>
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
      <h2 className="text-[1.1875rem] font-semibold">{label ?? c.label}</h2>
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
        <Stage title="Meeting" date={c.meeting.meeting_date}>
          <div className="flex flex-wrap gap-1.5">
            {(c.meeting.focus_items ?? []).map((id) => (
              <QPill key={id} id={id} size="sm" />
            ))}
          </div>
          <p className="t-caption mt-2 text-muted">
            {c.meeting.key_points?.length ?? 0} key points · {c.meeting.quotes?.length ?? 0} quotes
            {c.meeting.questions?.length ? ` · ${c.meeting.questions.filter((q) => q.asked).length} of ${c.meeting.questions.length} questions asked` : ""}
          </p>
        </Stage>
        <FlowArrow />
        <Stage title="Commitments">
          <div>
            <ul className="t-caption min-w-0 space-y-1">
              {items.map((x) => (
                <li key={x.commitment_id} className="flex items-center gap-1.5" title={x.text}>
                  <span className={`h-2 w-2 shrink-0 rounded-full ${DOT[x.status]}`} aria-hidden />
                  <span className="font-semibold">{x.item_id}</span>
                  <span className="truncate text-muted">{x.text}</span>
                </li>
              ))}
            </ul>
          </div>
        </Stage>
        <FlowArrow />
        <Stage title="Review" date={c.review?.held_date}>
          {c.review ? (
            <dl className="t-caption space-y-1.5">
              {[
                ["Did we do it?", firstWord(c.review.answer_did_we_do_it)],
                ["Did it help?", firstWord(c.review.answer_did_it_help)],
              ].map(([q, a]) => (
                <div key={q} className="flex items-center justify-between gap-2">
                  <dt className="text-muted">{q}</dt>
                  <dd className={`rounded-full px-2 py-0.5 font-semibold ${ANSWER_TONE[a] ?? "bg-chip"}`}>{a || "—"}</dd>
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
              <p className="font-semibold capitalize">{c.decision.choice === "new_focus" ? "Finished" : c.decision.choice.replace("_", " ")}</p>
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

const PROMISE_STATUS: Record<string, { label: string; icon: string; cls: string }> = {
  done: STATUS.complete,
  in_progress: STATUS.in_progress,
  not_started: STATUS.planned,
};

/** The latest cycle's commitments with their status (live in the current cycle, as confirmed at review when closed).
 *  The "x of y done" count is a count of rows the back end sent, not a statistic. */
function Promises({ cycle }: { cycle?: Cycle }) {
  const list = cycle?.commitments ?? [];
  if (!cycle || !list.length) return null;
  const done = list.filter((x) => x.tracked === "done").length;
  return (
    <Card current className="p-6">
      <div className="flex flex-wrap items-baseline gap-3">
        <h2 className="t-section mr-auto">What we promised</h2>
        <p className="text-[1.375rem] font-bold">
          {done} of {list.length} done
        </p>
      </div>
      <p className="t-small text-muted">
        {cycle.label} · <TextLink href="/summary">Cycle summary to share</TextLink>
      </p>
      <ul className="mt-3 divide-y divide-line">
        {list.map((x) => {
          const st = PROMISE_STATUS[x.tracked] ?? PROMISE_STATUS.not_started;
          return (
            <li key={x.commitment_id} className="flex flex-wrap items-center gap-3 py-2.5">
              <QPill id={x.item_id} size="sm" />
              <span className="min-w-[12rem] flex-1">{x.text}</span>
              {x.due_date && <span className="t-small text-muted">by {x.due_date}</span>}
              <span className={`t-small inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-semibold ${st.cls}`}>
                <span aria-hidden>{st.icon}</span>
                {st.label}
              </span>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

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

/** Timeline, one lane per decision and per cycle of this app (newest at the bottom). Names sit in a label column, each
 *  lane draws its own markers (● decision meeting or cycle start, ◆ follow-up review, ◇ review due), and the window is
 *  the last WINDOW_MONTHS months up to the next review, so the current cycle is never a sliver. Older lanes are cut at
 *  the left edge (◀) and keep their real date in the label. */
const WINDOW_MONTHS = 30;

function Timeline({
  past,
  cycles,
  today,
  nextReview,
  onJump,
}: {
  past: Past[];
  cycles: History["cycles"];
  today: string;
  nextReview: string | null;
  onJump: (id: string) => void;
}) {
  if (!today) return null;
  const t = (d: string) => Date.parse(d);
  type Lane = {
    key: string;
    label: string;
    sub: string;
    from: string;
    to: string;
    current: boolean;
    dots: string[];
    diamonds: string[];
    due: string | null;
    jump: string;
  };
  const lanes: Lane[] = [
    ...[...past]
      .sort((a, b) => t(a.decision_date) - t(b.decision_date))
      .map((d) => {
        const follow = d.followups?.map((f) => f.followup_date) ?? [];
        return {
          key: `p${d.decision_id}`,
          label: d.issue_focus,
          sub: d.decision_date.slice(0, 7),
          from: d.decision_date,
          to: follow.length ? follow[follow.length - 1] : d.decision_date,
          current: false,
          dots: [d.decision_date],
          diamonds: follow,
          due: null,
          jump: `past-${d.decision_id}`,
        };
      }),
    ...[...cycles]
      .sort((a, b) => a.cycle_number - b.cycle_number)
      .map((c) => {
        const active = c.status === "active";
        const due = active ? (c.next_review_date ?? nextReview) : null;
        const review = c.review?.held_date;
        return {
          key: `c${c.cycle_id}`,
          label: c.label,
          sub: active ? "now" : `closed ${c.closed_on?.slice(0, 7) ?? ""}`,
          from: c.started_on,
          to: c.closed_on ?? due ?? today,
          current: active,
          dots: [c.started_on],
          diamonds: review ? [review] : [],
          due,
          jump: `cycle-${c.cycle_number}`,
        };
      }),
  ];
  if (!lanes.length) return null;

  const last = Math.max(t(today), ...lanes.map((l) => t(l.to)), ...lanes.map((l) => (l.due ? t(l.due) : 0)));
  const end = new Date(last);
  end.setMonth(end.getMonth() + 1, 1);
  const earliest = new Date(Math.min(...lanes.map((l) => t(l.from))));
  const floor = new Date(end);
  floor.setMonth(floor.getMonth() - WINDOW_MONTHS - 1, 1);
  const start = new Date(Math.max(earliest.getTime(), floor.getTime()));
  start.setDate(1);

  const W = 960,
    LABEL = 150,
    L = LABEL + 12,
    R = 24,
    TOP = 22,
    ROW = 28,
    BAR = 16;
  const span = end.getTime() - start.getTime();
  const x = (d: string | number) =>
    L + ((Math.min(Math.max(typeof d === "string" ? t(d) : d, start.getTime()), end.getTime()) - start.getTime()) / span) * (W - L - R);
  const inWindow = (d: string) => t(d) >= start.getTime() && t(d) <= end.getTime();
  const H = TOP + lanes.length * ROW + 34;
  const axisY = TOP + lanes.length * ROW + 6;
  const months: Date[] = [];
  for (const m = new Date(start); m <= end; m.setMonth(m.getMonth() + 1)) months.push(new Date(m));
  const step = Math.max(1, Math.ceil(months.length / 7));
  const todayX = x(today);

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full min-w-[680px]" role="img" aria-label="Timeline of earlier decisions and this app's cycles">
      {/* month grid and axis */}
      {months.map((m, i) =>
        i % step === 0 ? (
          <g key={m.toISOString()}>
            <line x1={x(m.getTime())} x2={x(m.getTime())} y1={TOP - 4} y2={axisY} stroke="var(--line)" strokeOpacity="0.6" />
            <text x={x(m.getTime())} y={axisY + 18} textAnchor="middle" className="fill-[var(--muted)] text-[11px]">
              {m.toLocaleString("en", { month: "short" })} {m.getFullYear()}
            </text>
          </g>
        ) : null,
      )}
      <line x1={L} x2={W - R} y1={axisY} y2={axisY} stroke="var(--line)" />

      {lanes.map((l, i) => {
        const y = TOP + i * ROW + (ROW - BAR) / 2;
        const mid = y + BAR / 2;
        const x0 = x(l.from);
        const x1 = Math.max(x(l.to), x0 + (l.current ? 40 : 10));
        const clipped = !inWindow(l.from);
        return (
          <g key={l.key} className="cursor-pointer" onClick={() => onJump(l.jump)}>
            <title>{`${l.label} · ${l.sub} · click to jump`}</title>
            {i % 2 === 1 && <rect x={0} y={TOP + i * ROW} width={W} height={ROW} fill="var(--soft)" opacity="0.5" />}
            <text x={8} y={mid + 4} className={`text-[12px] font-semibold ${l.current ? "fill-[var(--action)]" : "fill-[var(--ink)]"}`}>
              {l.label}
            </text>
            <text x={LABEL} y={mid + 4} textAnchor="end" className="fill-[var(--muted)] text-[11px]">
              {l.sub}
            </text>
            <rect
              x={x0}
              y={y}
              width={x1 - x0}
              height={BAR}
              rx="4"
              fill={l.current ? "var(--tint)" : "var(--surface)"}
              stroke={l.current ? "var(--brand)" : "var(--line)"}
            />
            {clipped && (
              <text x={x0 + 3} y={mid + 4} className="fill-[var(--muted)] text-[10px]">
                ◀
              </text>
            )}
            {l.dots.filter(inWindow).map((d) => (
              <circle key={`d${d}`} cx={x(d)} cy={mid} r="4" fill={l.current ? "var(--action)" : "var(--ink)"} />
            ))}
            {l.diamonds.filter(inWindow).map((d) => (
              <path key={`f${d}`} d={`M${x(d)},${mid - 5} l5,5 l-5,5 l-5,-5z`} fill={l.current ? "var(--action)" : "var(--ink)"} />
            ))}
            {/* a short current cycle at the right edge: say its dates in words beside it */}
            {l.current && (
              <text x={x0 - 8} y={mid + 4} textAnchor="end" className="fill-[var(--action)] text-[11px]">
                started {l.from}
                {l.due ? ` · review due ${l.due}` : ""}
              </text>
            )}
            {l.due && <path d={`M${x(l.due)},${mid - 6} l6,6 l-6,6 l-6,-6z`} fill="var(--surface)" stroke="var(--action)" strokeWidth="2" />}
          </g>
        );
      })}

      <line x1={todayX} x2={todayX} y1={TOP - 6} y2={axisY} stroke="var(--ink)" strokeDasharray="2 3" />
      <text x={todayX} y={TOP - 9} textAnchor={todayX > W - R - 30 ? "end" : "middle"} className="fill-[var(--ink)] text-[11px] font-semibold">
        Today
      </text>
    </svg>
  );
}

/** Decision history: this app's cycles, then the team's earlier decisions as they were written. Read-only in Demo 0. */
/** SPEC 15.3 Edit confirmed record: the current meeting or review version opens on its step as a draft. Confirming
 *  it there writes a new version; the old one stays in this history (replaced_by). */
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
      <span className="t-small w-full text-muted">The current version stays here until you confirm the new one.</span>
      {feedback}
    </div>
  );
}

export default function HistoryPage() {
  const { state, m } = useTeam();
  const history = useData(api.history);
  const results = useData(api.results);
  const labels = Object.fromEntries((results?.items ?? []).map((i) => [i.item_id, i.label]));
  const [item, setItem] = useState("all");
  const [scope, setScope] = useState<string | null>(null); // Action tracking: "all", "c<cycle_id>" or "earlier"
  const jump = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

  if (!history) return null;
  const past = history.past_decisions.filter((d) => item === "all" || d.issue_focus === item);
  const items = [...new Set(history.past_decisions.map((d) => d.issue_focus))].sort();
  // A cycle shows here once it has a confirmed record; a new, empty cycle has nothing to look back on yet
  const cycles = history.cycles.filter((c) => c.records.length > 0);
  // the cycle being worked on (SPEC 15.1: one of several active cycles), else the oldest active one
  const active = cycles.find((c) => c.cycle_id === state?.cycle.cycle_id) ?? cycles.find((c) => c.status === "active");
  const closedCount = history.cycles.filter((c) => c.status !== "active").length;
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
        ? `${scoped.label} · ${scoped.status === "active" ? "live status from step 6" : scoped.tracked_as === "at_review" ? "as confirmed at its review" : "status when it closed"}`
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
  const note = (meaning: string, items: string) => (items ? `${meaning} · ${items}` : meaning);
  const reviews = history.past_decisions.reduce((n, d) => n + (d.followups?.length ?? 0), 0);
  const repeated = items.filter((i) => history.past_decisions.filter((d) => d.issue_focus === i).length > 1);

  return (
    <div className="mx-auto w-full max-w-[1040px] space-y-6 pb-12">
      <header className="flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1">
          <h1 className="t-title">Decision history</h1>
          <p className="mt-2 text-[1.0625rem] text-muted">What the team promised, and whether it got done.</p>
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
      <Promises cycle={active ?? cycles[0]} />

      {/* Jump to */}
      <Card className="sticky top-2 z-10 flex flex-wrap items-center gap-2 px-5 py-3">
        <span className="t-small mr-1 font-semibold">Jump to</span>
        {cycles.map((c) => (
          <button
            key={c.cycle_id}
            type="button"
            onClick={() => jump(`cycle-${c.cycle_number}`)}
            className={`press inline-flex cursor-pointer items-center gap-2 rounded-full px-4 py-1.5 font-semibold ${c.status === "active" ? "bg-brand text-white" : "border border-line hover:bg-soft"}`}
          >
            <span className="max-w-[16rem] truncate">{c.label}</span>
            {c.status === "active" && <span className="t-caption rounded-full bg-white px-1.5 text-action">Now</span>}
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
            <span className="t-small text-muted">{d.decision_date.slice(0, 7)}</span>
          </button>
        ))}
      </Card>

      {/* Summary tiles */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="p-5">
          <p className="t-small text-muted">Cycles in this app</p>
          {/* F-41: the current cycle counts even before it has a record (the list below shows only recorded ones) */}
          <p className="t-figure mt-1">{closedCount + (state?.cycle ? 1 : 0)}</p>
          <p className="t-small mt-1 text-muted">
            {closedCount} closed, {state?.cycle ? 1 : 0} current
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
          <p className="t-small mt-1 text-muted">
            {active?.next_review_date ? `Next one due ${active.next_review_date}` : "Next one is set with the meeting record"}
          </p>
        </Card>
      </div>
      {/* Action tracking: counts by status, donut + list */}
      <Card className="p-6">
        <h2 className="t-section">Action tracking</h2>
        <p className="t-small mb-3 text-muted">
          <span className="font-semibold text-ink">Actions are the steps the team agreed to try after a survey</span> · counted by status, not whether they
          worked
        </p>
        <div className="mb-4 flex flex-wrap gap-2" role="radiogroup" aria-label="Which actions to count">
          {[
            ...(appActions.length ? [{ key: "all", name: "All cycles" }] : []),
            ...cycles.filter((c) => c.commitments?.length).map((c) => ({ key: `c${c.cycle_id}`, name: c.label })),
            ...(earlier.length ? [{ key: "earlier", name: "Earlier records" }] : []),
          ].map((o) => (
            <button
              key={o.key}
              type="button"
              role="radio"
              aria-checked={scopeKey === o.key}
              onClick={() => setScope(o.key)}
              className={`press t-small max-w-[18rem] cursor-pointer truncate rounded-full px-3 py-1 font-semibold ${scopeKey === o.key ? "bg-ink text-white" : "border border-line hover:bg-soft"}`}
            >
              {o.name}
            </button>
          ))}
        </div>
        <StatusDonut
          label={scopeLabel}
          segments={[
            {
              label: "Done",
              count: done,
              color: "var(--brand)",
              note: note(
                "finished",
                itemsWith((s) => s === "done"),
              ),
            },
            {
              label: "In progress",
              count: inProgress,
              color: "var(--fall-bar)",
              dark: true,
              note: note(
                "started, not finished",
                itemsWith((s) => s === "in_progress"),
              ),
            },
            {
              label: "Not started",
              count: notStarted,
              color: "#a3a5a3",
              dark: true,
              note: note(
                "planned, not begun",
                itemsWith((s) => s === "not_started"),
              ),
            },
          ]}
        />
      </Card>

      {/* Timeline */}
      <Card className="px-6 py-4">
        <h2 className="t-panel">
          Timeline <span className="t-small font-normal text-muted">· click a band to jump to it</span>
        </h2>
        <div className="mt-2 overflow-x-auto">
          <Timeline past={past} cycles={cycles} today={state?.demo_today ?? ""} nextReview={active?.next_review_date ?? null} onJump={jump} />
        </div>
        <p className="t-caption mt-1 flex flex-wrap gap-x-5 text-muted">
          <span>● decision meeting</span>
          <span>◆ follow-up review</span>
          <span>◇ review due</span>
          <span>◀ started before the window (last 30 months)</span>
        </p>
      </Card>

      {/* This app's cycles */}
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
              <span className="t-small text-muted">
                Started {c.started_on}
                {c.closed_on && ` · Closed ${c.closed_on}`}
                {c.close_reason && ` · ${c.close_reason === "new focus" ? "finished" : c.close_reason}`}
              </span>
            </div>
            <div className="grid border-t border-line md:grid-cols-3">
              <div className="border-line p-5 md:border-r">
                <p className="t-small text-muted">Business goal</p>
                <p className="font-semibold">{c.goals.find((g) => !g.replaced_on)?.label ?? "Not set yet"}</p>
                {c.goals.some((g) => g.replaced_on) && (
                  <p className="t-small text-muted">
                    Earlier:{" "}
                    {c.goals
                      .filter((g) => g.replaced_on)
                      .map((g) => g.label)
                      .join(", ")}
                  </p>
                )}
              </div>
              <div className="border-line p-5 md:border-r">
                <p className="t-small text-muted">Team meeting</p>
                <p className="font-semibold">{c.records.find((r) => r.kind.includes("meeting"))?.confirmed_on ?? "Not recorded yet"}</p>
              </div>
              <div className="p-5">
                <p className="t-small text-muted">Record</p>
                <p className="font-semibold">
                  {/* the plan-check snapshot is stored with the meeting record; the manager confirms meetings, reviews and decisions */}
                  {(() => {
                    const shown = c.records.filter((r) => r.kind !== "plan_check");
                    return shown.length
                      ? shown
                          .map(
                            (r) =>
                              `${{ meeting: "Meeting", review: "Review", decision: "Decision", cycle_close: "Closed" }[r.kind] ?? r.kind} v${r.version}`,
                          )
                          .join(" · ")
                      : "Nothing confirmed yet";
                  })()}
                </p>
              </div>
            </div>
            <CycleFlow c={c} />
            {c.cycle_id === state?.cycle.cycle_id && <EditRecords stage={state.cycle.stage} editing={state.cycle.reopened_from != null} />}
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
