"use client";

import { GoalPath } from "@/components/GoalPath";
import { Feedback } from "@/components/Feedback";
import { useEffect, useState } from "react";
import { DateField } from "@/components/DateField";
import { ActionBar, Button, ButtonLink, Card, CheckIcon, Empty, Note, Page, PageHeader, QPill, Tag } from "@/components/ui";
import { Brand } from "@/components/Brand";
import { LockedStep, StepBanner, useStep } from "@/components/flow";
import { useAction } from "@/components/useAction";
import { api, type CardRow, type KitData, type KitQuestion, type LastTimeRow, type QuestionRow } from "@/lib/api";
import { QuestionPicker, SourceTag } from "@/components/QuestionList";
import { MEETING_DATE_KEY, readLocal, writeLocal } from "@/lib/local";
import { tomorrow, unsigned, year } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Part = 1 | 2 | 3;
const PARTS: { n: Part; name: string }[] = [
  { n: 1, name: "Choose topics" },
  { n: 2, name: "Check the kit" },
  { n: 3, name: "Get ready" },
];

/** Clickable 3-part stepper; only one part shows at a time (ui_reference R). */
function Stepper({ part, setPart }: { part: Part; setPart: (p: Part) => void }) {
  return (
    <div className="grid gap-3 md:grid-cols-3" role="tablist" aria-label="Plan the meeting">
      {PARTS.map((p) => {
        const active = p.n === part;
        const done = p.n < part;
        return (
          <button
            key={p.n}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => setPart(p.n)}
            className={`press flex cursor-pointer items-center gap-3 rounded-[10px] px-4 py-3 text-left ${active ? "border-2 border-brand bg-surface" : "border border-line bg-soft hover:bg-surface"}`}
          >
            <span
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full font-semibold ${
                done ? "bg-brand text-white" : active ? "bg-ink text-white" : "border border-muted/60 text-muted"
              }`}
              aria-hidden
            >
              {done ? <CheckIcon size={14} /> : p.n}
            </span>
            <span className="leading-tight">
              <span className="t-caption block text-muted">Step {p.n} of 3</span>
              <span className="text-[1.0625rem] font-semibold">{p.name}</span>
            </span>
          </button>
        );
      })}
    </div>
  );
}

function topicHint(c: CardRow, prev: string | null) {
  if (c.role === "strength") return "Start with what works.";
  if (c.decline) return `Fell ${unsigned(c.change)}${prev ? ` since ${prev}` : ""}.`;
  if (c.manager_driven) return "Depends a lot on you as manager.";
  return "One of the two lowest this survey.";
}

type KitDraft = NonNullable<KitData["draft"]>;

/** "Gallup · {title}, p. {page}" for a question or guidance line that cites a passage (SPEC 6.6), else "Project-authored". */
function sourceLabel(draft: KitDraft, ids: string[], gallup: boolean) {
  if (!gallup) return "Project-authored";
  const s = draft.sources.find((x) => ids.includes(x.chunk_id));
  return s ? `Gallup · ${s.title}, p. ${s.page_or_section}` : "Gallup";
}

/** Choose an item to regenerate (OPEN_ITEMS #68). Nothing shows while the kit cannot be changed. */
type Pick = { on: (i: number) => boolean; toggle: (i: number) => void } | null;
function PickBox({ pick, i, label }: { pick: Pick; i: number; label: string }) {
  if (!pick) return null;
  return (
    <input
      type="checkbox"
      checked={pick.on(i)}
      onChange={() => pick.toggle(i)}
      aria-label={`Choose to regenerate: ${label}`}
      className="mt-1 h-4 min-h-0 w-4 shrink-0 accent-[var(--brand)]"
    />
  );
}

function Questions({ draft, list, pick }: { draft: KitDraft; list: KitQuestion[]; pick: Pick }) {
  return (
    <ul className="space-y-3">
      {list.map((q, i) => (
        <li
          key={`${q.item_id}-${i}`}
          className={`flex gap-3 rounded-lg border border-l-4 border-l-brand p-3 ${pick?.on(i) ? "border-brand bg-tint/40" : "border-line"}`}
        >
          <PickBox pick={pick} i={i} label={q.text} />
          <div className="min-w-0 flex-1">
            <p className="flex flex-wrap items-center gap-2">
              {/* a question to ask in the meeting, not a survey item (judges: tell the two apart) */}
              <span className="t-caption font-semibold uppercase tracking-wide text-action">Ask the team</span>
              {q.item_id && <QPill id={q.item_id} size="sm" />}
              <Tag tone={q.source === "gallup" ? "green" : "neutral"}>{sourceLabel(draft, q.citation_ids, q.source === "gallup")}</Tag>
            </p>
            <p className="voice mt-1.5 text-[1.0625rem]">{q.text}</p>
          </div>
        </li>
      ))}
    </ul>
  );
}

/** One "Last time on {item}" row: a Decision History row or an earlier app commitment (agent.db, names replaced). */
function LastTimeItem({ row, pick, i }: { row: LastTimeRow; pick: Pick; i: number }) {
  const text = row.decision_summary ?? row.action_text ?? row.what_was_done;
  const when = row.date ?? row.decided_on ?? ((row.cycle ?? row.cycle_no) ? `Cycle ${row.cycle ?? row.cycle_no}` : null);
  const status = row.follow_up_label ?? row.assessment_at_the_time ?? (row.status ? String(row.status).replace("_", " ") : null);
  return (
    <li>
      <p className="flex items-center gap-2 font-semibold">
        {row.item_id && <QPill id={String(row.item_id)} size="sm" />} {when}
        <span className="t-small font-normal text-muted">{row.kind === "commitment" ? "Earlier commitment" : "Earlier decision"}</span>
      </p>
      {text && <p className="voice mt-1 text-[1.0625rem]">{text}</p>}
      {status && <p className="t-small mt-1 text-muted">{status}</p>}
      {row.follow_up && (
        <p className="mt-2 flex items-start gap-2 rounded-lg border-l-4 border-brand bg-tint/40 px-3 py-2">
          <svg aria-hidden width="16" height="16" viewBox="0 0 16 16" className="mt-1 shrink-0 text-action">
            <path d="M3 2v6a3 3 0 0 0 3 3h7M10 8l3 3-3 3" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span className="flex-1">
            <span className="t-caption mr-2 font-semibold uppercase tracking-wide text-action">Ask the team</span>
            {row.follow_up.text}
          </span>
          <PickBox pick={pick} i={i} label={row.follow_up.text} />
        </p>
      )}
    </li>
  );
}

/** What "Print kit" prints (and only that): the kit as one document for the meeting (SPEC 6.6 step 2, part 3).
 *  The app frame and the step 2 controls are hidden when printing (globals.css). */
/** The kit at a glance (UX review: the page's point in 5 seconds): how to open, the three questions to ask first and the
 *  time. Everything is the saved draft's own text; the full kit stays one click away. */
function KitGlance({ draft, questions, onPresent, onChoose }: { draft: KitDraft; questions: QuestionRow[]; onPresent: () => void; onChoose?: () => void }) {
  const first = draft.agenda[0];
  const ticked = questions.filter((q) => q.ask);
  return (
    <div className="mt-5 grid gap-3 md:grid-cols-[1fr_2fr_auto]">
      <div className="rounded-lg border border-line bg-surface p-3">
        <p className="t-caption font-semibold uppercase tracking-wide text-muted">Open with</p>
        <p className="mt-1 font-semibold">{first ? first.title : "Thank the team"}</p>
        {first && <p className="t-small text-muted">{first.purpose}</p>}
      </div>
      {/* the meeting's question list: kit, last time and the team's questions in one ticked, ordered list */}
      <div className="rounded-lg border border-l-4 border-line border-l-brand bg-surface p-3">
        <p className="t-caption font-semibold uppercase tracking-wide text-action">Questions for the meeting ({ticked.length})</p>
        {ticked.length ? (
          <ol className="mt-1 list-decimal space-y-1 pl-5">
            {ticked.slice(0, 3).map((q) => (
              <li key={q.text}>
                {q.text} {q.source !== "ai" && <SourceTag source={q.source} />}
              </li>
            ))}
          </ol>
        ) : (
          <p className="t-small mt-1 text-muted">No questions ticked yet.</p>
        )}
        {ticked.length > 3 && <p className="t-small mt-1 text-muted">and {ticked.length - 3} more</p>}
        {onChoose && (
          <button type="button" onClick={onChoose} className="t-small mt-2 min-h-8 cursor-pointer font-semibold text-action hover:underline">
            Choose and order the questions ({questions.length})
          </button>
        )}
      </div>
      <div className="rounded-lg border border-line bg-surface p-3">
        <p className="t-caption font-semibold uppercase tracking-wide text-muted">Time</p>
        <p className="mt-1 text-2xl font-semibold">{draft.minutes} min</p>
        <button type="button" onClick={onPresent} className="press t-small mt-2 cursor-pointer rounded-lg border border-brand px-3 py-1.5 font-semibold text-action hover:bg-tint">
          ▶ Meeting mode
        </button>
      </div>
    </div>
  );
}

/** Meeting mode (UX review item 25): large type, one slide at a time, for a shared screen or projector. Arrow keys
 *  or the buttons move; Esc closes. Shows the saved kit's own text only: the agenda, then each question to ask. */
function MeetingMode({ draft, questions, onClose }: { draft: KitDraft; questions: QuestionRow[]; onClose: () => void }) {
  // the ticked questions in the manager's order (the meeting's question list), after the agenda
  const slides = [
    ...draft.agenda.map((a) => ({ kicker: `${a.minutes} min · agenda`, text: a.title, sub: a.purpose })),
    ...questions
      .filter((q) => q.ask)
      .map((q) => ({ kicker: `${q.source === "team" ? "From the team" : q.source === "follow_up" ? "Last time" : "Ask the team"}${q.item_id ? ` · ${q.item_id}` : ""}`, text: q.text, sub: "" })),
  ];
  const [i, setI] = useState(0);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "ArrowRight" || e.key === " ") setI((n) => Math.min(n + 1, slides.length - 1));
      if (e.key === "ArrowLeft") setI((n) => Math.max(n - 1, 0));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose, slides.length]);
  const slide = slides[i];
  return (
    <div role="dialog" aria-label="Meeting mode" className="fixed inset-0 z-50 flex flex-col bg-bar px-6 py-6 text-white md:px-16 md:py-10">
      <div className="flex items-center gap-4">
        <span className="t-small text-white/70">
          {i + 1} / {slides.length}
        </span>
        <button type="button" onClick={onClose} className="press ml-auto cursor-pointer rounded-lg border border-white/30 px-4 py-2 font-semibold hover:bg-white/10">
          Close (Esc)
        </button>
      </div>
      <div className="flex flex-1 flex-col justify-center">
        <p className="text-[1.125rem] font-semibold uppercase tracking-wide text-[#7fd1a5]">{slide?.kicker}</p>
        <p className="mt-4 max-w-[30ch] text-[2rem] font-bold leading-tight md:text-[3.25rem]">{slide?.text}</p>
        {slide?.sub && <p className="mt-4 max-w-[50ch] text-[1.25rem] text-white/80 md:text-[1.5rem]">{slide.sub}</p>}
      </div>
      <div className="flex gap-3">
        <button type="button" disabled={i === 0} onClick={() => setI(i - 1)} className="press min-h-12 cursor-pointer rounded-lg border border-white/30 px-6 font-semibold disabled:opacity-40">
          ← Back
        </button>
        <button
          type="button"
          disabled={i >= slides.length - 1}
          onClick={() => setI(i + 1)}
          className="press min-h-12 flex-1 cursor-pointer rounded-lg bg-brand px-6 text-[1.125rem] font-bold disabled:opacity-40 md:flex-none"
        >
          Next →
        </button>
      </div>
    </div>
  );
}

function PrintKit({ draft, team, goal, date }: { draft: KitDraft; team: string; goal: string | null; date: string }) {
  const section = "mt-5 break-inside-avoid";
  const groups = (list: KitQuestion[]) =>
    [...new Set(list.map((q) => q.item_id ?? "General"))].map((id) => ({ id, qs: list.filter((q) => (q.item_id ?? "General") === id) }));
  return (
    <article className="hidden text-[11pt] print:block leading-snug text-black">
      <Brand tagline />
      <h1 className="mt-3 text-[18pt] font-bold">Team conversation kit</h1>
      <p className="mt-1">
        {team}
        {goal ? ` · Goal: ${goal}` : ""} · {draft.minutes} minutes · Topics: {draft.ticked_items.join(", ")}
        {date ? ` · Meeting ${date}` : ""}
      </p>
      <section className={section}>
        <h2 className="text-[13pt] font-semibold">Agenda</h2>
        <table className="mt-1 w-full border-collapse">
          <tbody>
            {draft.agenda.map((a, i) => (
              <tr key={i} className="border-b border-gray-300 align-top">
                <td className="w-20 py-1 font-semibold">{a.minutes} min</td>
                <td className="py-1">
                  <b>{a.title}</b> · {a.purpose}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      {draft.questions_to_explore.length > 0 && (
        <section className={section}>
          <h2 className="text-[13pt] font-semibold">Questions to ask</h2>
          {groups(draft.questions_to_explore).map((g) => (
            <div key={g.id} className="mt-1">
              <p className="font-semibold">{g.id}</p>
              <ul className="list-disc pl-5">
                {g.qs.map((q, i) => (
                  <li key={i}>
                    {q.text} <span className="text-gray-600">({sourceLabel(draft, q.citation_ids, q.source === "gallup")})</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>
      )}
      {draft.questions_from_team.length > 0 && (
        <section className={section}>
          <h2 className="text-[13pt] font-semibold">Questions from the team</h2>
          <ul className="list-disc pl-5">
            {draft.questions_from_team.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </section>
      )}
      {draft.self_reflection.length > 0 && (
        <section className={section}>
          <h2 className="text-[13pt] font-semibold">For you, before the meeting</h2>
          <ul className="list-disc pl-5">
            {draft.self_reflection.map((q, i) => (
              <li key={i}>{q.text}</li>
            ))}
          </ul>
        </section>
      )}
      {(draft.last_time.length > 0 || draft.carryovers.length > 0) && (
        <section className={section}>
          <h2 className="text-[13pt] font-semibold">Last time on these topics</h2>
          <ul className="list-disc pl-5">
            {draft.carryovers.map((c) => (
              <li key={`c${c.commitment_id}`}>
                {c.item_id} · still open from last cycle · {c.text}
              </li>
            ))}
            {draft.last_time.map((r, i) => (
              <li key={i}>
                {r.item_id} · {r.date ?? r.decided_on ?? (r.cycle ? `cycle ${r.cycle}` : "")} · {r.decision_summary ?? r.action_text ?? r.what_was_done}
                {r.follow_up && <div className="italic">→ Ask the team: {r.follow_up.text}</div>}
              </li>
            ))}
          </ul>
        </section>
      )}
      {(draft.goal_framing || draft.guidance.length > 0) && (
        <section className={section}>
          <h2 className="text-[13pt] font-semibold">Gallup guidance</h2>
          <ul className="list-disc pl-5">
            {draft.goal_framing && <li>{draft.goal_framing}</li>}
            {draft.guidance.map((g, i) => (
              <li key={i}>
                {g.kind === "quote" ? `“${g.text}”` : g.text} <span className="text-gray-600">({sourceLabel(draft, g.citation_ids, true)})</span>
              </li>
            ))}
          </ul>
        </section>
      )}
      <p className="mt-6 border-t border-gray-300 pt-2 text-[9pt] text-gray-600">
        {(draft.kit_source ?? draft.source) === "model" ? "AI draft, checked by the manager." : "Template kit."} EnvolAI · synthetic demo data. Do not share individual
        survey answers.
      </p>
    </article>
  );
}

function ReadyCheck({ title, text, aside, on, toggle }: { title: string; text: string; aside?: React.ReactNode; on: boolean; toggle: () => void }) {
  return (
    <li className="flex flex-wrap items-center gap-4 border-t border-line py-4">
      <button
        type="button"
        role="checkbox"
        aria-checked={on}
        aria-label={title}
        onClick={toggle}
        className={`flex h-7 w-7 shrink-0 cursor-pointer items-center justify-center rounded-full border-2 ${on ? "border-brand bg-brand text-white" : "border-muted/60"}`}
      >
        {on && <CheckIcon size={14} />}
      </button>
      <div className="min-w-0 flex-1">
        <p className="text-[1.0625rem] font-semibold">{title}</p>
        <p className="text-muted">{text}</p>
      </div>
      {aside}
    </li>
  );
}

/** Step 2 of 7: plan the meeting. The kit asks questions; it never offers possible causes. */
export default function KitPage() {
  const { m, state, teamId } = useTeam();
  const results = useData(api.results);
  const kit = useData(api.kit);
  const flow = useStep(2);
  const [editingKit, setEditingKit] = useState(false); // Edit on a finished kit: changed in place, nothing after it depends on it
  const readOnly = flow.readOnly && !editingKit;
  const draft = kit?.draft ?? null;
  const [presenting, setPresenting] = useState(false);
  const [choosing, setChoosing] = useState(false); // the question list picker, opened from the glance
  const scores = useData(api.scores);
  const history = useData(api.history);
  const { run, feedback, pending } = useAction();
  const cards = (state?.cycle.step ?? 0) >= 1 ? (results?.cards ?? []) : [];
  const [part, setPart] = useState<Part>(1);
  // SPEC 6.6 Step 2: the manager ticks one or two opportunities (recommended one; the first is ticked by default). The
  // strength is ticked by default and discussed first; it can be left out (OPEN_ITEMS #67)
  const [ticked, setTicked] = useState<string[] | null>(null);
  const [withStrength, setWithStrength] = useState<boolean | null>(null);
  const [chosenMinutes, setMinutes] = useState<number | null>(null);
  const minutes = chosenMinutes ?? draft?.minutes ?? kit?.default_minutes ?? 30;
  const [tab, setTab] = useState(0);
  const [ready, setReady] = useState<Record<string, boolean>>({});
  const [meetingDate, setMeetingDate] = useState("");
  const strength = cards.find((c) => c.role === "strength");
  const opps = cards.filter((c) => c.role !== "strength");
  // the kit's own ticks when it exists, else the first opportunity (SPEC 6.6)
  const opportunities = ticked ?? draft?.ticked_items.filter((id) => id !== strength?.item_id) ?? opps.slice(0, 1).map((c) => c.item_id);
  const strengthOn = withStrength ?? (draft ? Boolean(strength && draft.ticked_items.includes(strength.item_id)) : true);
  const selected = [...(strength && strengthOn ? [strength.item_id] : []), ...opportunities];
  const prevYear = scores && scores.years.length > 1 ? year(scores.years[scores.years.length - 2].survey_id) : null;
  const managerDriven = cards.filter((c) => selected.includes(c.item_id) && c.manager_driven);
  const kitTopics = draft?.ticked_items ?? selected;
  const lastTime = selected.map((id) => history?.past_decisions.find((d) => d.issue_focus === id)).filter((d): d is NonNullable<typeof d> => Boolean(d));

  // A kit that already exists opens on "Check the kit" (once per team, so the manager can still go back to part 1).
  const hasDraft = Boolean(draft);
  useEffect(() => {
    if (!hasDraft) return;
    const id = requestAnimationFrame(() => setPart((p) => (p === 1 ? 2 : p)));
    return () => cancelAnimationFrame(id);
  }, [hasDraft, teamId]);

  // The meeting date chosen here becomes the default date in step 5 (kept in this browser).
  useEffect(() => {
    const id = requestAnimationFrame(() => setMeetingDate(readLocal(MEETING_DATE_KEY(teamId))));
    return () => cancelAnimationFrame(id);
  }, [teamId]);
  const pickDate = (d: string) => {
    setMeetingDate(d);
    writeLocal(MEETING_DATE_KEY(teamId), d);
  };

  async function createKit() {
    const r = await run("generate_kit", { opportunities, minutes, include_strength: strengthOn });
    if (r?.ok) {
      setPart(2);
      setEditingKit(false);
    }
  }

  // the items chosen in the open part; Regenerate redoes those, or the whole part when none is chosen
  const [chosen, setChosen] = useState<number[]>([]);
  const can = !readOnly && Boolean(draft);
  const pick: Pick = can
    ? { on: (i) => chosen.includes(i), toggle: (i) => setChosen((c) => (c.includes(i) ? c.filter((x) => x !== i) : [...c, i])) }
    : null;
  const regenerate = async (part: string) => {
    const r = await run("regenerate_kit_part", chosen.length ? { part, indexes: chosen } : { part });
    if (r?.ok) setChosen([]);
  };
  // a used-up GW quota says so, so nobody mistakes it for a broken setup (OPEN_ITEMS #69)
  const fallbackNote =
    draft?.model_error === "RATE_LIMITED"
      ? `${m("RATE_LIMITED")} This kit has the template agenda only; Regenerate all when the AI is back.`
      : "The AI draft was unavailable, so this kit has the template agenda only. Add your own questions.";
  const lastTimeRows = draft ? draft.last_time : [];
  const tabs: { name: string; part?: string; hint: string; body: React.ReactNode }[] = [
    {
      name: "Agenda",
      part: "agenda",
      hint: `${draft?.minutes ?? minutes} min`,
      body: draft ? (
        <ol className="space-y-3">
          {draft.agenda.map((a, i) => (
            <li key={`${a.title}-${i}`} className="flex gap-4 border-b border-line pb-3 last:border-0">
              <PickBox pick={pick} i={i} label={a.title} />
              <span className="w-16 shrink-0 font-semibold tabular-nums">{a.minutes} min</span>
              <span>
                <span className="block font-semibold">{a.title}</span>
                <span className="t-small text-muted">{a.purpose}</span>
              </span>
            </li>
          ))}
        </ol>
      ) : (
        <Empty title={m("EMPTY_STEP_2")}>Minutes per part, the strength first.</Empty>
      ),
    },
    {
      name: "Questions to ask",
      part: "questions_to_explore",
      hint: draft ? `${draft.questions_to_explore.length} questions` : "From the kit",
      body: (
        <>
          {draft?.questions_to_explore.length ? (
            <Questions draft={draft} list={draft.questions_to_explore} pick={pick} />
          ) : (
            <Empty title="No questions yet.">
              {(draft?.kit_source ?? draft?.source) === "fallback"
                ? fallbackNote
                : "Questions for the ticked topics appear here as an AI draft once the kit is created."}
            </Empty>
          )}
          <h4 className="mt-6 font-semibold">Questions from the team</h4>
          {draft?.questions_from_team.length ? (
            <ul className="mt-2 space-y-2">
              {draft.questions_from_team.map((q) => (
                <li key={q} className="rounded-lg border border-line p-3">
                  <Tag tone="fall">From the team</Tag>
                  <p className="voice mt-1.5 text-[1.0625rem]">{q}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="t-small mt-1 text-muted">None yet. Step 4 (optional) collects anonymous questions from the team.</p>
          )}
        </>
      ),
    },
    // SPEC 6.6: "For you, before" only when a ticked item is manager-driven (the kit's self_reflection is not empty)
    ...((draft ? draft.self_reflection.length > 0 : managerDriven.length > 0)
      ? [
          {
            name: "For you, before",
            part: "self_reflection",
            hint: draft ? `${draft.self_reflection.length} questions` : managerDriven.map((c) => c.item_id).join(", "),
            body: draft ? (
              <>
                <p className="mb-3 text-muted">Think about these before the meeting. They are for you, not the team.</p>
                <Questions draft={draft} list={draft.self_reflection} pick={pick} />
              </>
            ) : (
              <p>{managerDriven.map((c) => c.item_id).join(" and ")} depend most on you. The kit adds a few questions to think about first.</p>
            ),
          },
        ]
      : []),
    {
      name: `Last time on ${kitTopics.join(", ") || "these topics"}`,
      part: lastTimeRows.length ? "follow_ups" : undefined,
      hint: draft
        ? lastTimeRows.length || draft.carryovers.length
          ? "Earlier decisions"
          : "Nothing earlier"
        : lastTime.length
          ? "Earlier decisions"
          : "Nothing earlier",
      body: draft ? (
        lastTimeRows.length || draft.carryovers.length ? (
          <ul className="space-y-4">
            {draft.carryovers.map((c) => (
              <li key={`carry-${c.commitment_id}`}>
                <p className="flex items-center gap-2 font-semibold">
                  <QPill id={c.item_id} size="sm" /> <span className="t-small font-normal text-muted">Still open from last cycle · {c.progress.replace("_", " ")}</span>
                </p>
                <p className="voice mt-1 text-[1.0625rem]">{c.text}</p>
              </li>
            ))}
            {lastTimeRows.map((row, i) => (
              <LastTimeItem key={i} row={row} pick={pick} i={i} />
            ))}
          </ul>
        ) : (
          <p className="text-muted">The team has no earlier decision on these topics.</p>
        )
      ) : lastTime.length ? (
        <ul className="space-y-4">
          {lastTime.map((d) => (
            <li key={d.decision_id}>
              <p className="flex items-center gap-2 font-semibold">
                <QPill id={d.issue_focus} size="sm" /> {d.decision_date}
              </p>
              <p className="voice mt-1 text-[1.0625rem]">{d.intervention}</p>
              <p className="t-small mt-1 text-muted">{d.notes}</p>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-muted">The team has no earlier decision on these topics.</p>
      ),
    },
    {
      name: "Gallup guidance",
      part: "guidance",
      hint: draft ? `${draft.guidance.length + (draft.goal_framing ? 1 : 0)} with sources` : "Sources",
      body:
        draft && (draft.guidance.length || draft.goal_framing) ? (
          <ul className="space-y-3">
            {draft.goal_framing && (
              <li className="rounded-lg border border-line p-3">
                <Tag tone="green">{sourceLabel(draft, draft.goal_framing_citation_ids, true)}</Tag>
                <p className="mt-1.5">{draft.goal_framing}</p>
              </li>
            )}
            {draft.guidance.map((g, i) => (
              <li key={i} className={`flex gap-3 rounded-lg border p-3 ${pick?.on(i) ? "border-brand bg-tint/40" : "border-line"}`}>
                <PickBox pick={pick} i={i} label={g.text} />
                <div className="min-w-0 flex-1">
                  <Tag tone="green">{sourceLabel(draft, g.citation_ids, true)}</Tag>
                  <p className={`mt-1.5 ${g.kind === "quote" ? "voice text-[1.0625rem]" : ""}`}>{g.kind === "quote" ? `“${g.text}”` : g.text}</p>
                  {g.kind === "summary" && <p className="t-caption mt-1 text-muted">Summary of the source</p>}
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-muted">
            {(draft?.kit_source ?? draft?.source) === "fallback"
              ? fallbackNote
              : draft
                ? "No verified Gallup source matched these topics, so this kit has no Gallup guidance. Its questions are marked Project-authored."
                : "Quotes with their source appear here once the kit is created."}
          </p>
        ),
    },
  ];
  const tabIndex = Math.min(tab, tabs.length - 1);

  const bars: Record<Part, React.ReactNode> = {
    1: readOnly ? (
      <ActionBar label="Step 1 of 3" next="The kit stays as it was used">
        <Button variant="primary" icon="arrow" onClick={() => setPart(2)}>
          See the kit
        </Button>
      </ActionBar>
    ) : (
      <ActionBar label="Step 1 of 3" next="Pick the topics, then create the kit">
        <Button variant="primary" icon="arrow" busy={pending === "generate_kit"} busyLabel="Creating the kit…" onClick={createKit}>
          Create the kit
        </Button>
      </ActionBar>
    ),
    2: (
      <ActionBar label="Step 2 of 3" next="Check the questions for the meeting, then continue">
        <Button variant="dark" onClick={() => setPart(1)}>
          Back
        </Button>
        <Button variant="primary" icon="arrow" onClick={() => setPart(3)}>
          The kit looks right
        </Button>
      </ActionBar>
    ),
    3: (
      <ActionBar label="Step 3 of 3" next="Hold the meeting, then record what was agreed">
        <Button variant="dark" onClick={() => setPart(2)}>
          Back to the kit
        </Button>
        <ButtonLink href="/meeting" variant="primary" icon="arrow">
          After the meeting: record it
        </ButtonLink>
      </ActionBar>
    ),
  };

  if (!flow.open) return <LockedStep screen={2} title="Plan the meeting" />;
  return (
    <Page wide bar={bars[part]}>
      {draft && <PrintKit draft={draft} team={state?.team.team_name ?? ""} goal={state?.goal?.label ?? null} date={meetingDate} />}
      <div className="no-print space-y-6">
        <PageHeader step={2} title="Plan the meeting">
          About 10 minutes: pick the topics, check the kit, get ready.
        </PageHeader>

        {editingKit ? (
          <div role="status" className="t-small flex flex-wrap items-center gap-3 rounded-lg border-2 border-brand bg-tint/40 px-4 py-3">
            <p className="min-w-0 flex-1">
              <span className="font-semibold">Editing · </span>
              {m("EDIT_KIT_NOTE")}
            </p>
            <Button variant="outline" onClick={() => setEditingKit(false)}>
              Stop editing
            </Button>
          </div>
        ) : (
          <StepBanner screen={2} onEdit={() => setEditingKit(true)} />
        )}
        <GoalPath goal={state?.goal?.label} items={cards} />
        <Stepper part={part} setPart={setPart} />

        {part === 1 && (
          <Card className="p-6">
            <h2 className="t-section">What should the meeting cover?</h2>
            <p className="t-small mt-1 text-muted">Tick one or two opportunities (one is usually enough). The strength opens the meeting unless you untick it.</p>
            {cards.length === 0 ? (
              <div className="mt-4">
                <Empty title="Set a business goal in step 1 to see this cycle’s three items." />
              </div>
            ) : (
              <div className="mt-4 grid gap-4 md:grid-cols-3">
                {cards.map((c) => {
                  const isStrength = c.role === "strength";
                  const on = selected.includes(c.item_id);
                  return (
                    <label
                      key={c.item_id}
                      className={`flex cursor-pointer gap-3 rounded-[10px] p-4 ${on ? "border-2 border-brand bg-tint/40" : "border border-line"}`}
                    >
                      <input
                        type="checkbox"
                        checked={on}
                        disabled={readOnly}
                        onChange={() =>
                          isStrength ? setWithStrength(!on) : setTicked(on ? opportunities.filter((x) => x !== c.item_id) : [...opportunities, c.item_id])
                        }
                        className="mt-1 h-5 min-h-0 w-5 shrink-0 accent-[var(--brand)]"
                      />
                      <span>
                        <span className="flex items-center gap-2">
                          <QPill id={c.item_id} decline={c.decline} rise={c.role === "strength"} />
                          <span className="t-small text-muted">{isStrength ? "Strength · opens the meeting" : "Opportunity"}</span>
                        </span>
                        {/* the Q12 statement people rated (survey item), shown apart from the questions to ask the team */}
                        <span className="mt-2 block rounded-md bg-soft px-2.5 py-1.5">
                          <span className="t-caption block font-semibold uppercase tracking-wide text-muted">Q12 survey item · what people rated</span>
                          <span className="voice block text-[1.0625rem] leading-snug">{c.text}</span>
                        </span>
                        <span className="t-small mt-1 block text-muted">{topicHint(c, prevYear)}</span>
                      </span>
                    </label>
                  );
                })}
              </div>
            )}
            <label className="mt-5 flex items-center gap-3">
              Meeting length
              <select value={minutes} disabled={readOnly} onChange={(e) => setMinutes(Number(e.target.value))} className="px-3 font-semibold">
                {(kit?.minutes_options ?? [minutes]).map((mins) => (
                  <option key={mins} value={mins}>
                    {mins} minutes
                  </option>
                ))}
              </select>
            </label>
            {feedback}
          </Card>
        )}

        {part === 2 && (
          <Card className="p-6">
            <div className="flex flex-wrap items-start gap-3">
              <div className="min-w-0 flex-1">
                <h2 className="t-section">Check the kit</h2>
                <p className="mt-1 text-muted">
                  {readOnly
                    ? "The kit as it was used in the meeting."
                    : "This is what you take into the meeting. Open the whole kit to change or regenerate a part."}
                </p>
              </div>
              <span className="t-small flex items-center gap-2 self-center text-muted">
                {(draft?.kit_source ?? draft?.source) === "model" ? (
                  <>
                    <span>Written by AI · edit anything</span>
                    <Feedback kind="kit" onBad={readOnly ? undefined : createKit} badLabel="Write the kit again" onUndo={() => run("restore_draft", { kind: "kit" })} />
                  </>
                ) : draft ? (
                  <Tag>Template</Tag>
                ) : null}
                {!draft && "No kit yet"}
              </span>
              {!readOnly && (
                <Button busy={pending === "generate_kit"} busyLabel="Regenerating…" onClick={createKit}>
                  Regenerate all
                </Button>
              )}
            </div>
            {draft && (
              <KitGlance
                draft={draft}
                questions={kit?.question_list ?? []}
                onPresent={() => setPresenting(true)}
                onChoose={(state?.cycle.stage ?? 0) <= 3 ? () => setChoosing(!choosing) : undefined}
              />
            )}
            {draft && choosing && (state?.cycle.stage ?? 0) <= 3 && (
              <div className="mt-3 rounded-lg border border-line bg-surface p-4">
                <p className="font-semibold">Tick what to ask, in the order you will ask it</p>
                <p className="t-small mb-3 text-muted">The team’s questions and last time’s follow-ups start ticked, with the kit’s first three.</p>
                <QuestionPicker rows={kit?.question_list ?? []} onSave={(b) => run("save_question_list", b)} />
              </div>
            )}
            {draft && presenting && <MeetingMode draft={draft} questions={kit?.question_list ?? []} onClose={() => setPresenting(false)} />}
            <details className="mt-5" open={editingKit || undefined}>
              <summary className="font-semibold text-action">See or change the whole kit (agenda, questions, guidance)</summary>
            <div className="mt-4 grid gap-5 md:grid-cols-[220px_1fr]">
              <div role="tablist" aria-orientation="vertical" className="flex flex-col gap-2">
                {tabs.map((t, i) => (
                  <button
                    key={t.name}
                    type="button"
                    role="tab"
                    aria-selected={tabIndex === i}
                    onClick={() => {
                      setTab(i);
                      setChosen([]);
                    }}
                    className={`press cursor-pointer rounded-lg px-4 py-2.5 text-left ${tabIndex === i ? "border-l-4 border-brand bg-tint" : "bg-soft hover:bg-chip"}`}
                  >
                    <span className="block font-semibold">{t.name}</span>
                    <span className="t-small text-muted">{t.hint}</span>
                  </button>
                ))}
              </div>
              <div role="tabpanel">
                <div className="mb-3 flex flex-wrap items-center gap-3">
                  <h3 className="t-section">{tabs[tabIndex].name}</h3>
                  {can && tabs[tabIndex].part && (
                    <span className="t-small ml-auto flex items-center gap-3">
                      {chosen.length > 0 && (
                        <button type="button" onClick={() => setChosen([])} className="cursor-pointer text-muted hover:underline">
                          Clear
                        </button>
                      )}
                      <button
                        type="button"
                        disabled={pending === "regenerate_kit_part"}
                        onClick={() => regenerate(tabs[tabIndex].part!)}
                        className="cursor-pointer font-semibold text-action hover:underline disabled:cursor-wait disabled:opacity-60"
                      >
                        {pending === "regenerate_kit_part" ? "Regenerating…" : chosen.length ? `↻ Regenerate ${chosen.length} chosen` : "↻ Regenerate this part"}
                      </button>
                    </span>
                  )}
                </div>
                {tabs[tabIndex].body}
              </div>
            </div>
            </details>
            {feedback}
          </Card>
        )}

        {part === 3 && (
          <Card className="p-6">
            <h2 className="t-section mb-2">Get ready for the meeting</h2>
            <ul>
              <ReadyCheck
                on={Boolean(ready.date)}
                toggle={() => setReady((r) => ({ ...r, date: !r.date }))}
                title="Pick the meeting date"
                text="Used as the date of the meeting record."
                aside={<DateField label="Meeting date" value={meetingDate} min={tomorrow(state?.demo_today)} onChange={pickDate} className="min-h-11" />}
              />
              {/* optional steps 3 and 4 (SPEC 15.2): ticked once done there */}
              <ReadyCheck
                on={Boolean(state?.cycle.invite_sent_on)}
                toggle={() => undefined}
                title="Invite the team (optional)"
                text={state?.cycle.invite_sent_on ? `Invitation sent on ${state.cycle.invite_sent_on}` : "Find a time most people are free and send a short invitation"}
                aside={<ButtonLink href="/invite">{state?.cycle.invite_sent_on ? "See replies" : "Invite the team"}</ButtonLink>}
              />
              <ReadyCheck
                on={Boolean(state?.cycle.form_opened_on)}
                toggle={() => undefined}
                title="Ask the team for questions (optional)"
                text={state?.cycle.form_opened_on ? "The team's anonymous form is open" : "An anonymous form: where to start, and what they want to raise"}
                aside={<ButtonLink href="/input">{state?.cycle.form_opened_on ? "See answers" : "Gather input"}</ButtonLink>}
              />
              <ReadyCheck
                on={Boolean(ready.print)}
                toggle={() => setReady((r) => ({ ...r, print: !r.print }))}
                title="Print the kit or open it on screen (optional)"
                text={draft ? "Prints the kit only: agenda, questions, guidance and sources" : "Create the kit first"}
                aside={
                  // buttons are never disabled (SPEC 5.3.2): without a kit, this one goes back to create it
                  <Button variant="outline" onClick={() => (draft ? window.print() : setPart(1))}>
                    {draft ? "Print kit" : "Create the kit first"}
                  </Button>
                }
              />
              <ReadyCheck
                on={Boolean(ready.notes)}
                toggle={() => setReady((r) => ({ ...r, notes: !r.notes }))}
                title="During the meeting, take notes"
                text="Paper or any document · add them in step 5"
              />
            </ul>
            <Note>An optional checklist for you: you can go on without ticking everything. The ticks are not saved or sent; the meeting counts as done once its record is confirmed in step 5.</Note>
          </Card>
        )}
      </div>
    </Page>
  );
}
