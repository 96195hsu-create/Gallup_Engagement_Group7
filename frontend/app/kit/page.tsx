"use client";

import { Feedback } from "@/components/Feedback";
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { DateField } from "@/components/DateField";
import { ActionBar, Button, ButtonLink, Card, CheckIcon, ChevronIcon, Empty, Page, PageHeader, PartTabs, QPill, ROLE_TEXT, Tag } from "@/components/ui";
import { Brand } from "@/components/Brand";
import { LockedStep, StepBanner, useStep } from "@/components/flow";
import { useAction } from "@/components/useAction";
import { BusyScreen } from "@/components/BusyScreen";
import { api, type CardRow, type KitData, type KitQuestion, type LastTimeRow, type QuestionRow } from "@/lib/api";
import { MEETING_DATE_KEY, READY_KEY, readLocal, writeLocal } from "@/lib/local";
import { tomorrow, unsigned, year } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Part = 1 | 2 | 3;
const PARTS: { n: Part; name: string }[] = [
  { n: 1, name: "Choose topics" },
  { n: 2, name: "Check the kit" },
  { n: 3, name: "Get ready" },
];

function topicHint(c: CardRow, prev: string | null) {
  if (c.role === "strength") return "Start with what works.";
  if (c.decline) return `Fell ${unsigned(c.change)}${prev ? ` since ${prev}` : ""}.`;
  if (c.manager_driven) return "Depends a lot on you as manager.";
  return "One of the two lowest this survey.";
}

type KitDraft = NonNullable<KitData["draft"]>;

/** Circular arrow for "regenerate" buttons (user request 2026-11-17: icons instead of button words). */
function RedoIcon() {
  return (
    <svg aria-hidden width="16" height="16" viewBox="0 0 16 16">
      <path d="M13 8a5 5 0 1 1-1.5-3.6M13 2.5v3h-3" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/** "Gallup · {title}, p. {page}" for a question or guidance line that cites a passage (SPEC 6.6), else "Written by the app". */
function sourceLabel(draft: KitDraft, ids: string[], gallup: boolean) {
  if (!gallup) return "Written by the app";
  const s = draft.sources.find((x) => ids.includes(x.chunk_id));
  // shorter: no file number and no second "Gallup" ("01 Gallup Employee Engagement Hierarchy" -> "Employee Engagement
  // Hierarchy"); the passage it cites is unchanged
  return s ? `Gallup · ${shortTitle(s.title)}, p. ${s.page_or_section}` : "Gallup";
}
const shortTitle = (t: string) => t.replace(/^\d+\s+/, "").replace(/^Gallup\s+/, "");

/** Choose an item to regenerate (OPEN_ITEMS #68). Nothing shows while the kit cannot be changed. */
type Pick = { on: (i: number) => boolean; toggle: (i: number) => void } | null;
/** In pick mode (after the ↻ at the top of a part) each row gets a box: tick one or several to regenerate. */
function PickBox({ pick, i, label }: { pick: Pick; i: number; label: string }) {
  if (!pick) return null;
  return (
    <input
      type="checkbox"
      checked={pick.on(i)}
      onChange={() => pick.toggle(i)}
      aria-label={`Regenerate: ${label}`}
      className="ml-auto mt-1 size-5 shrink-0 cursor-pointer accent-[var(--action)]"
    />
  );
}

/** Every question shown is asked in the meeting. × takes one out (saved at once in the meeting's question list);
 *  the ones taken out wait under "Removed" with Put back. `edit` is false while read-only or picking to regenerate. */
type Ask = { removed: (text: string) => boolean; remove: (text: string) => void; putBack: (text: string) => void; edit: boolean } | null;

function RemoveButton({ ask, text }: { ask: Ask; text: string }) {
  if (!ask?.edit) return null;
  return (
    <button
      type="button"
      onClick={() => ask.remove(text)}
      aria-label={`Remove from the meeting: ${text}`}
      title="Remove from the meeting"
      className="press -mr-1 -mt-0.5 flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-full text-muted opacity-0 transition-opacity hover:bg-soft hover:text-ink focus:opacity-100 group-hover:opacity-100"
    >
      <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden>
        <path d="M3 3l8 8M11 3l-8 8" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      </svg>
    </button>
  );
}

/** The questions taken out of the meeting, folded at the bottom of their tab, each with Put back. */
function Removed({ ask, texts }: { ask: Ask; texts: string[] }) {
  const out = texts.filter((t) => ask?.removed(t));
  if (!out.length) return null;
  return (
    <details className="mt-6 text-muted">
      <summary className="t-small cursor-pointer">Removed ({out.length})</summary>
      <ul className="mt-2 space-y-1.5">
        {out.map((t) => (
          <li key={t} className="t-small flex items-start gap-3">
            <span className="flex-1 line-through decoration-muted/50">{t}</span>
            {ask?.edit && (
              <button type="button" onClick={() => ask.putBack(t)} className="shrink-0 cursor-pointer text-action hover:underline">
                Put back
              </button>
            )}
          </li>
        ))}
      </ul>
    </details>
  );
}

/** Key words stand out in a long line: a survey item ("Q04") and the business goal get a soft highlight. */
function Marked({ text, terms = [] }: { text: string; terms?: (string | null | undefined)[] }) {
  const words = terms.filter((t): t is string => Boolean(t)).map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const parts = text.split(new RegExp(`(Q\\d{2}${words.map((w) => `|${w}`).join("")})`, "gi"));
  return <>{parts.map((p, i) => (i % 2 ? <mark key={i} className="rounded bg-tint px-1 text-ink">{p}</mark> : p))}</>;
}

/** Who a list of questions is for: the team in the meeting, or the manager alone beforehand. Icon and colour say it
 *  before the words do, so the two tabs never look alike. */
function Audience({ who }: { who: "team" | "you" }) {
  const team = who === "team";
  return (
    <p className={`mb-5 flex items-center gap-3 rounded-lg px-4 py-3 text-[1.0625rem] ${team ? "bg-tint text-ink" : "border border-dashed border-ink/40 bg-soft text-ink"}`}>
      <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full ${team ? "bg-brand text-white" : "bg-ink text-white"}`} aria-hidden>
        {team ? (
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
            <circle cx="7" cy="7" r="2.6" /><circle cx="14" cy="7.5" r="2.2" /><path d="M2.5 16c.6-2.6 2.4-4 4.5-4s3.9 1.4 4.5 4M12 12.2c2.3-.4 4.4.9 5 3.8" />
          </svg>
        ) : (
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
            <circle cx="10" cy="6.5" r="3" /><path d="M4 17c.8-3.2 3.2-5 6-5s5.2 1.8 6 5" />
          </svg>
        )}
      </span>
      <span>{team ? "Ask the team, in the meeting." : "For you alone, before the meeting. The team doesn’t see these."}</span>
    </p>
  );
}

/** The Q12 statement without a leading "Q04 ", to spot a "question" that only repeats the item. */
const bare = (t: string) => t.replace(/^Q\d{2}\s+/, "").trim().toLowerCase();
const repeatsItem = (q: KitQuestion, itemText: (id: string) => string) => Boolean(q.item_id) && bare(q.text) === bare(itemText(q.item_id!));

/** Questions grouped under the survey item they are about: the item's statement once as the group heading
 *  (so "Q04" reads as "survey item 4", not "question 4"), then each question large, the source small after it. */
function Questions({ draft, list, pick, ask = null }: { draft: KitDraft; list: KitQuestion[]; pick: Pick; ask?: Ask }) {
  const results = useData(api.results);
  const itemText = (id: string) => results?.cards?.find((c) => c.item_id === id)?.text ?? results?.items?.find((x) => x.item_id === id)?.text ?? "";
  const rows = list.map((q, i) => ({ q, i })).filter(({ q }) => !repeatsItem(q, itemText) && !ask?.removed(q.text));
  const groups = [...new Set(rows.map(({ q }) => q.item_id ?? ""))];
  return (
    <div className="space-y-7">
      {groups.map((id) => (
        <section key={id || "other"}>
          {id && (
            <h4 className="mb-3 flex items-start gap-3 border-b-2 border-ink pb-2">
              <QPill id={id} size="sm" />
              <span className="text-muted">
                <span className="sr-only">About survey item {id}: </span>
                {itemText(id)}
              </span>
            </h4>
          )}
          <ul className="space-y-2">
            {rows
              .filter(({ q }) => (q.item_id ?? "") === id)
              .map(({ q, i }) => (
                <li key={`${id}-${i}`} className={`group flex items-start gap-3 rounded-lg border px-4 py-3 ${pick?.on(i) ? "border-brand bg-tint/40" : "border-line bg-surface"}`}>
                  <div className="min-w-0 flex-1">
                    <p className="text-[1.125rem] leading-relaxed">{q.text}</p>
                    <p className="t-caption mt-1 text-muted/80">{sourceLabel(draft, q.citation_ids, q.source === "gallup")}</p>
                  </div>
                  <RemoveButton ask={ask} text={q.text} />
                  <PickBox pick={pick} i={i} label={q.text} />
                </li>
              ))}
          </ul>
        </section>
      ))}
    </div>
  );
}

/** What each agenda part is for, as a quiet grey tag under its title (one colour for all, so nothing pulls the eye). */
const AGENDA_KIND = { open: "Open", discuss: "Discuss", reflect: "Reflect", plan: "Plan" } as const;

/** The agenda as a timeline to scan (user request 2026-11-17): first, in one line, what the meeting should end with;
 *  then each part on a rail, the minutes small and grey on the left, the title alone and strong. The purpose opens
 *  in place on a click, so the page shows the whole meeting at once. */
type AgendaEdit = { move: (i: number, to: number) => void; busy: boolean } | null;

function AgendaList({ draft, pick, goal, edit }: { draft: KitDraft; pick: Pick; goal: string | null; edit: AgendaEdit }) {
  const [open, setOpen] = useState<number[]>([]);
  const toggle = (i: number) => setOpen((o) => (o.includes(i) ? o.filter((x) => x !== i) : [...o, i]));
  const n = draft.agenda.length;
  // one handle per part: drag it to a new place, or focus it and press ↑ ↓
  const [drag, setDrag] = useState<number | null>(null);
  const [over, setOver] = useState<number | null>(null);
  const drop = () => {
    if (edit && drag != null && over != null && drag !== over) edit.move(drag, over);
    setDrag(null);
    setOver(null);
  };
  const grip = (i: number, title: string) => (
    <button
      type="button"
      draggable
      onDragStart={(e) => {
        e.dataTransfer.effectAllowed = "move";
        setDrag(i);
      }}
      onDragEnd={() => {
        setDrag(null);
        setOver(null);
      }}
      onKeyDown={(e) => {
        const to = e.key === "ArrowUp" ? i - 1 : e.key === "ArrowDown" ? i + 1 : null;
        if (to == null || !edit || edit.busy || to < 0 || to >= n) return;
        e.preventDefault();
        edit.move(i, to);
      }}
      aria-label={`Move ${title}: drag, or press the up and down arrow keys`}
      title="Drag to move"
      className="press flex h-8 w-8 cursor-grab items-center justify-center rounded-full text-muted hover:bg-soft hover:text-ink active:cursor-grabbing"
    >
      <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden fill="currentColor">
        <circle cx="5" cy="3" r="1.2" /><circle cx="9" cy="3" r="1.2" /><circle cx="5" cy="7" r="1.2" /><circle cx="9" cy="7" r="1.2" /><circle cx="5" cy="11" r="1.2" /><circle cx="9" cy="11" r="1.2" />
      </svg>
    </button>
  );
  return (
    <>
      <p className="mb-7 flex flex-wrap items-center gap-x-2 gap-y-1 rounded-lg bg-soft px-4 py-3 text-[1.0625rem]">
        <span className="font-semibold">By the end: a few team actions on</span>
        {draft.ticked_items.map((id) => (
          <QPill key={id} id={id} size="sm" />
        ))}
        {goal && <span className="text-muted">for {goal}</span>}
      </p>
      <ol>
        {draft.agenda.map((a, i) => {
          const last = i === n - 1;
          const isOpen = open.includes(i);
          return (
            <li
              key={`${a.title}-${i}`}
              onDragOver={(e) => {
                if (drag == null) return;
                e.preventDefault();
                setOver(i);
              }}
              onDrop={(e) => {
                e.preventDefault();
                drop();
              }}
              className={`grid grid-cols-[3.5rem_14px_1fr_auto] gap-x-3 rounded-lg ${pick?.on(i) ? "bg-tint/40" : ""} ${drag === i ? "opacity-40" : ""} ${
                drag != null && over === i && over !== drag ? (over < drag ? "shadow-[0_-3px_0_var(--brand)]" : "shadow-[0_3px_0_var(--brand)]") : ""
              }`}
            >
              <span className="t-small pt-[0.3rem] text-right tabular-nums text-muted">{a.minutes} min</span>
              {/* the rail: a dot per part, joined by a line */}
              <span className="relative flex justify-center" aria-hidden>
                <span className="relative z-10 mt-[0.55rem] h-2.5 w-2.5 rounded-full border-2 border-ink/60 bg-surface" />
                {!last && <span className="absolute bottom-0 top-[1.1rem] w-0.5 bg-ink/20" />}
              </span>
              <div className={`min-w-0 ${last ? "pb-2" : "pb-9"}`}>
                <button type="button" onClick={() => toggle(i)} aria-expanded={isOpen} className="flex w-full cursor-pointer items-start gap-2 text-left">
                  <span className="flex-1">
                    <span className="block text-[1.125rem] font-semibold leading-snug text-ink">{a.title}</span>
                    {a.kind && <span className="t-caption mt-1.5 inline-block rounded bg-soft px-2 py-0.5 text-muted">{AGENDA_KIND[a.kind]}</span>}
                  </span>
                  <ChevronIcon className={`mt-1.5 ${isOpen ? "rotate-90" : ""}`} />
                </button>
                {isOpen && <p className="t-small mt-2 leading-relaxed text-muted">{a.purpose}</p>}
              </div>
              {edit && (
                <span className="-mt-1 flex items-start">
                  {grip(i, a.title)}
                  <PickBox pick={pick} i={i} label={a.title} />
                </span>
              )}
            </li>
          );
        })}
      </ol>
    </>
  );
}

/** Gallup guidance: one card per line, the goal line first with its own Regenerate; the source as a quiet chip. */
function GuidanceList({ draft, goal, pick }: { draft: KitDraft; goal?: string | null; pick: Pick }) {
  const where = (ids: string[]) => {
    const s = draft.sources.find((x) => ids.includes(x.chunk_id));
    return s ? { title: shortTitle(s.title), page: `p. ${s.page_or_section}` } : { title: "Gallup", page: "" };
  };
  const lines = [
    ...(draft.goal_framing ? [{ key: "goal", text: draft.goal_framing, at: where(draft.goal_framing_citation_ids), i: -1 }] : []),
    ...draft.guidance.map((g, i) => ({ key: String(i), text: g.kind === "quote" ? `“${g.text}”` : g.text, at: where(g.citation_ids), i })),
  ];
  return (
    <ul className="space-y-2">
      {lines.map((l) => (
        <li key={l.key} className={`group flex items-start gap-3 rounded-lg border px-4 py-3 ${pick?.on(l.i) ? "border-brand bg-tint/40" : "border-line bg-surface"}`}>
          <div className="min-w-0 flex-1">
            <p className="text-[1.125rem] leading-relaxed text-ink">
              <Marked text={l.text} terms={[goal]} />
            </p>
            <p className="mt-2">
              <span className="t-caption rounded bg-soft px-2 py-0.5 text-muted">
                {l.at.title === "Gallup" ? "Gallup" : `Gallup · ${l.at.title}`}
                {l.at.page && `, ${l.at.page}`}
              </span>
            </p>
          </div>
          <PickBox pick={pick} i={l.i} label={l.text} />
        </li>
      ))}
    </ul>
  );
}

/** One "Last time on {item}" row: a Decision History row or an earlier app commitment (agent.db, names replaced). */
function LastTimeItem({ row, pick, i, ask = null }: { row: LastTimeRow; pick: Pick; i: number; ask?: Ask }) {
  const text = row.decision_summary ?? row.action_text ?? row.what_was_done;
  const when = row.date ?? row.decided_on ?? ((row.cycle ?? row.cycle_no) ? `Cycle ${row.cycle ?? row.cycle_no}` : null);
  const status = row.follow_up_label ?? row.assessment_at_the_time ?? (row.status ? String(row.status).replace("_", " ") : null);
  return (
    <li className="group">
      <p className="flex items-center gap-2 font-semibold">
        {row.item_id && <QPill id={String(row.item_id)} size="sm" />} {when}
      </p>
      {text && <p className="mt-1">{text}</p>}
      {status && <p className="t-small mt-1 text-muted">{status}</p>}
      {row.follow_up && !ask?.removed(row.follow_up.text) && (
        <p className="group mt-2 flex items-start gap-2 rounded-lg border-l-4 border-brand bg-tint/40 px-3 py-2">
          <svg aria-hidden width="16" height="16" viewBox="0 0 16 16" className="mt-1 shrink-0 text-action">
            <path d="M3 2v6a3 3 0 0 0 3 3h7M10 8l3 3-3 3" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span className="flex-1">{row.follow_up.text}</span>
          <RemoveButton ask={ask} text={row.follow_up.text} />
          <PickBox pick={pick} i={i} label={row.follow_up.text} />
        </p>
      )}
    </li>
  );
}

/** What "Print kit" prints (and only that): the kit as one document for the meeting (SPEC 6.6 step 2, part 3).
 *  The app frame and the step 2 controls are hidden when printing (globals.css). */
/** "Present" (meeting mode, UX review item 25; redesigned 2026-11-17): one slide at a time for a shared screen. Each
 *  agenda part, then the ticked questions asked in it (questionHome), with a progress bar, the part's purpose tag and
 *  what comes next. Arrow keys or the buttons move; Esc closes. Shows the saved kit's own text only. */
function MeetingMode({ draft, questions, onClose }: { draft: KitDraft; questions: QuestionRow[]; onClose: () => void }) {
  const ticked = questions.filter((q) => q.ask);
  const SOURCE = { team: "From the team", follow_up: "Last time", ai: "" } as const;
  type Slide = { kind: "part"; n: number; minutes: number; tag?: string; text: string; sub: string } | { kind: "question"; part: string; source: string; text: string };
  const slides: Slide[] = draft.agenda.flatMap((a, n) => [
    { kind: "part" as const, n, minutes: a.minutes, tag: a.kind ? AGENDA_KIND[a.kind] : undefined, text: a.title, sub: a.purpose },
    ...ticked
      .filter((q) => questionHome(draft.agenda, q) === n)
      .map((q) => ({ kind: "question" as const, part: a.title, source: SOURCE[q.source], text: q.text })),
  ]);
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
  const next = slides[i + 1];
  if (!slide) return null;
  return createPortal(
    <div role="dialog" aria-label="Present the kit" className="fixed inset-0 z-50 flex flex-col bg-bar text-white">
      {/* progress: one segment per slide, the parts a little taller */}
      <div className="flex gap-1 px-6 pt-5 md:px-16" aria-hidden>
        {slides.map((x, n) => (
          <span key={n} className={`flex-1 rounded-full ${x.kind === "part" ? "h-1.5" : "h-1"} ${n <= i ? "bg-[#7fd1a5]" : "bg-white/20"}`} />
        ))}
      </div>
      <div className="flex items-center gap-4 px-6 pt-4 md:px-16">
        <span className="t-small text-white/60 tabular-nums">
          {i + 1} / {slides.length}
        </span>
        <button type="button" onClick={onClose} className="press ml-auto cursor-pointer rounded-lg border border-white/30 px-4 py-2 font-semibold hover:bg-white/10">
          Close (Esc)
        </button>
      </div>
      <div className="flex flex-1 flex-col justify-center px-6 md:px-16">
        {slide.kind === "part" ? (
          <>
            <p className="flex flex-wrap items-center gap-3">
              <span className="rounded-full bg-[#7fd1a5] px-3 py-1 font-semibold tabular-nums text-bar">{slide.minutes} min</span>
              {slide.tag && <span className="rounded-full border border-white/40 px-3 py-1 text-white/80">{slide.tag}</span>}
              <span className="t-small text-white/50">
                Part {slide.n + 1} of {draft.agenda.length}
              </span>
            </p>
            <p className="mt-6 max-w-[24ch] text-[2.25rem] font-semibold leading-tight md:text-[3.5rem]">{slide.text}</p>
            <p className="mt-5 max-w-[48ch] text-[1.25rem] text-white/75 md:text-[1.5rem]">{slide.sub}</p>
          </>
        ) : (
          <>
            <p className="t-section text-[#7fd1a5]">
              Ask the team · {slide.part}
              {slide.source && <span className="ml-2 font-normal text-white/60">({slide.source})</span>}
            </p>
            <p className="voice mt-6 max-w-[30ch] text-[2.25rem] leading-snug md:text-[3.25rem]">“{slide.text}”</p>
          </>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-3 px-6 pb-8 md:px-16">
        <button type="button" disabled={i === 0} onClick={() => setI(i - 1)} className="press min-h-12 cursor-pointer rounded-lg border border-white/30 px-6 font-semibold disabled:opacity-40">
          ← Back
        </button>
        <span className="t-small mx-auto hidden text-white/50 md:block">{next ? `Next: ${next.kind === "part" ? next.text : "a question"}` : "Last slide"}</span>
        <button
          type="button"
          disabled={i >= slides.length - 1}
          onClick={() => setI(i + 1)}
          className="press min-h-12 cursor-pointer rounded-lg bg-brand px-6 font-semibold disabled:opacity-40"
        >
          Next →
        </button>
      </div>
    </div>,
    document.body,
  );
}

/** The meeting handout (user request 2026-11-17): previewed first, then saved as a PDF or printed from the browser's
 *  own dialog (no new dependency). Laid out like "Your meeting": a header strip, what to think about first, the agenda
 *  on a rail with each part's ticked questions under it, then Gallup's words with short sources. On paper, only this
 *  prints (globals.css #print-kit). */
function PrintKit({ draft, questions, team, goal, date }: { draft: KitDraft; questions: QuestionRow[]; team: string; goal: string | null; date: string }) {
  const asked = questions.filter((q) => q.ask);
  const total = draft.agenda.reduce((t, a) => t + a.minutes, 0);
  const SOURCE = { team: "From the team", follow_up: "Last time", ai: "" } as const;
  const fact = (label: string, value: React.ReactNode) => (
    <div>
      <p className="text-[8.5pt] uppercase tracking-wide text-gray-500">{label}</p>
      <p className="mt-0.5 text-[11pt] font-semibold">{value}</p>
    </div>
  );
  return (
    <article id="print-kit" className="mx-auto max-w-[760px] bg-white text-[10.5pt] leading-relaxed text-[#1f2321]">
      <header className="flex items-center justify-between border-b-[3px] border-[#1f6f43] pb-3">
        <Brand />
        <p className="text-[9pt] text-gray-500">Team conversation kit</p>
      </header>
      <h1 className="mt-5 text-[22pt] font-bold leading-tight">{team || "Your team"}</h1>
      <div className="mt-3 grid grid-cols-4 gap-4 rounded-lg bg-[#f2f6f3] px-4 py-3">
        {fact("Meeting", date || "Date to set")}
        {fact("Length", `${total} min`)}
        {fact("Goal", goal ?? "Not set")}
        {fact("Topics", draft.ticked_items.join(", "))}
      </div>

      {draft.self_reflection.length > 0 && (
        <section className="mt-6 break-inside-avoid rounded-lg border border-dashed border-gray-400 px-4 py-3">
          <h2 className="text-[11pt] font-semibold">Before the meeting, for you alone</h2>
          <ul className="mt-1.5 list-disc space-y-1 pl-5">
            {draft.self_reflection.map((q, i) => (
              <li key={i}>{q.text}</li>
            ))}
          </ul>
        </section>
      )}

      <section className="mt-7">
        <h2 className="border-b border-gray-300 pb-1 text-[13pt] font-semibold">The meeting</h2>
        <ol className="mt-3">
          {draft.agenda.map((a, i) => {
            const mine = asked.filter((q) => questionHome(draft.agenda, q) === i);
            const last = i === draft.agenda.length - 1;
            return (
              <li key={i} className="grid break-inside-avoid grid-cols-[3.2rem_14px_1fr] gap-x-3">
                <span className="pt-0.5 text-right text-[9.5pt] tabular-nums text-gray-500">{a.minutes} min</span>
                <span className="relative flex justify-center" aria-hidden>
                  <span className="relative z-10 mt-[0.45rem] h-2.5 w-2.5 rounded-full border-2 border-[#1f6f43] bg-white" />
                  {!last && <span className="absolute bottom-0 top-[1rem] w-0.5 bg-gray-300" />}
                </span>
                <div className={last ? "" : "pb-5"}>
                  <p className="flex items-baseline gap-2">
                    <span className="text-[11.5pt] font-semibold">{a.title}</span>
                    {a.kind && <span className="rounded bg-gray-100 px-1.5 text-[8.5pt] text-gray-600">{AGENDA_KIND[a.kind]}</span>}
                  </p>
                  <p className="text-[9.5pt] text-gray-600">{a.purpose}</p>
                  {mine.length > 0 && (
                    <ul className="mt-2 space-y-1.5">
                      {mine.map((q) => (
                        <li key={q.text} className="rounded-md border-l-[3px] border-[#1f6f43] bg-[#f7f9f8] px-3 py-1.5">
                          {q.text}
                          {SOURCE[q.source] && <span className="text-[9pt] text-gray-500"> · {SOURCE[q.source]}</span>}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </li>
            );
          })}
        </ol>
      </section>

      {(draft.goal_framing || draft.guidance.length > 0) && (
        <section className="mt-7 break-inside-avoid">
          <h2 className="border-b border-gray-300 pb-1 text-[13pt] font-semibold">Gallup guidance</h2>
          <ul className="mt-2 space-y-2.5">
            {draft.goal_framing && (
              <li>
                {draft.goal_framing}
                <span className="block text-[8.5pt] text-gray-500">{sourceLabel(draft, draft.goal_framing_citation_ids, true)}</span>
              </li>
            )}
            {draft.guidance.map((g, i) => (
              <li key={i}>
                {g.kind === "quote" ? `“${g.text}”` : g.text}
                <span className="block text-[8.5pt] text-gray-500">{sourceLabel(draft, g.citation_ids, true)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <p className="mt-8 border-t border-gray-300 pt-2 text-[8pt] text-gray-500">
        {(draft.kit_source ?? draft.source) === "model" ? "AI draft, checked by the manager." : "Template kit."} EnvolAI · synthetic demo data. Do not share individual
        survey answers.
      </p>
    </article>
  );
}

/** "Preview & save PDF": the handout on screen first, so the manager decides before anything is saved or printed. */
function KitPreview({ onClose, children }: { onClose: () => void; children: React.ReactNode }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  // straight under <body>, so no layer of the page (its bar included) can sit over it
  return createPortal(
    <div role="dialog" aria-label="Kit preview" className="fixed inset-0 z-50 flex flex-col bg-ink/50 print:static print:bg-white">
      <div className="no-print flex items-center gap-3 bg-surface px-5 py-3 shadow">
        <p className="mr-auto font-semibold">Preview of the meeting kit</p>
        <Button variant="secondary" onClick={onClose}>
          Close
        </Button>
        <Button variant="primary" onClick={() => window.print()}>
          Save as PDF or print
        </Button>
      </div>
      <div className="flex-1 overflow-y-auto p-6 print:overflow-visible print:p-0">
        <div className="mx-auto max-w-[820px] rounded-lg bg-white p-10 shadow-lg print:max-w-none print:p-0 print:shadow-none">{children}</div>
      </div>
    </div>,
    document.body,
  );
}

/** The agenda part a ticked question is asked in: the part that names its survey item, else the first "Discuss"
 *  part, else the longest one. The run-sheet and Meeting mode use the same order. */
function questionHome(agenda: KitDraft["agenda"], q: QuestionRow) {
  const named = q.item_id ? agenda.findIndex((a) => `${a.title} ${a.purpose}`.includes(q.item_id!)) : -1;
  if (named >= 0) return named;
  const discuss = agenda.findIndex((a) => a.kind === "discuss");
  return discuss >= 0 ? discuss : agenda.reduce((b, a, i) => (a.minutes > agenda[b].minutes ? i : b), 0);
}

/** Part 3's run-sheet (user request 2026-11-17), under "Get ready": the whole meeting at a glance. What to think
 *  about first (folded), then one line per agenda part with how many questions are asked in it (see questionHome). */
function RunSheet({ draft, questions, date, onChange }: { draft: KitDraft; questions: QuestionRow[]; date: string; onChange: (tab: number) => void }) {
  // compact under "Get ready" (user request 2026-11-17): one line per part with its question count; a click opens it
  const [open, setOpen] = useState<number[]>([]);
  const toggle = (i: number) => setOpen((o) => (o.includes(i) ? o.filter((x) => x !== i) : [...o, i]));
  const agenda = draft.agenda;
  const total = agenda.reduce((t, a) => t + a.minutes, 0);
  const asked = questions.filter((q) => q.ask);
  const SOURCE = { team: "From the team", follow_up: "Last time", ai: "" } as const;
  return (
    <Card className="p-6">
      <div className="mb-4 flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <h2 className="t-section">Your meeting</h2>
        <span className="t-small text-muted">
          {date || "No date yet"} · {total} min
        </span>
        <button type="button" onClick={() => onChange(0)} className="t-small ml-auto cursor-pointer text-action hover:underline">
          Change in the kit
        </button>
      </div>
      {draft.self_reflection.length > 0 && (
        <details className="mb-4 rounded-lg border border-dashed border-ink/40 bg-soft px-4 py-2.5">
          <summary className="cursor-pointer">
            Before, for you alone <span className="t-small text-muted">· {draft.self_reflection.length} questions</span>
          </summary>
          <ul className="t-small mt-2 list-disc space-y-1 pl-5">
            {draft.self_reflection.map((q) => (
              <li key={q.text}>{q.text}</li>
            ))}
          </ul>
        </details>
      )}
      <ol className="divide-y divide-line border-y border-line">
        {agenda.map((a, i) => {
          const mine = asked.filter((q) => questionHome(agenda, q) === i);
          const isOpen = open.includes(i);
          const head = (
            <>
              <span className="t-small w-14 shrink-0 tabular-nums text-muted">{a.minutes} min</span>
              <span className="flex-1 font-semibold">{a.title}</span>
              {mine.length > 0 && <span className="t-small text-muted">{mine.length} questions</span>}
              {mine.length > 0 && <ChevronIcon className={isOpen ? "rotate-90" : ""} />}
            </>
          );
          return (
            <li key={`${a.title}-${i}`} className="py-2.5">
              {mine.length ? (
                <button type="button" onClick={() => toggle(i)} aria-expanded={isOpen} className="flex w-full cursor-pointer items-center gap-3 text-left">
                  {head}
                </button>
              ) : (
                <p className="flex items-center gap-3">{head}</p>
              )}
              {isOpen && (
                <ul className="mb-1 ml-[4.25rem] mt-2 space-y-1.5">
                  {mine.map((q) => (
                    <li key={q.text} className="t-small">
                      {q.text}
                      {SOURCE[q.source] && <span className="text-muted"> · {SOURCE[q.source]}</span>}
                    </li>
                  ))}
                </ul>
              )}
            </li>
          );
        })}
      </ol>
      {asked.length === 0 && (
        <p className="t-small mt-2 text-muted">
          No questions in the meeting yet.{" "}
          <button type="button" onClick={() => onChange(1)} className="cursor-pointer text-action hover:underline">
            See the questions
          </button>
        </p>
      )}
    </Card>
  );
}

/** Part 3's checklist row. */
function ReadyCheck({ title, text, optional = false, aside, on, toggle }: { title: string; text?: string; optional?: boolean; aside?: React.ReactNode; on: boolean; toggle: () => void }) {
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
        <p className="t-panel">
          {title}
          {optional && <span className="t-small ml-2 font-normal text-muted">optional</span>}
        </p>
        {text && <p className="t-small text-muted">{text}</p>}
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
  const [previewing, setPreviewing] = useState(false); // the handout preview, before saving or printing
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
  const [seen, setSeen] = useState<string[]>([]); // kit tabs opened since the page loaded: each gets a check
  // "Get ready" ticks kept in this browser per team, so going to steps 3 and 4 and back keeps them (user request)
  const [ready, setReadyState] = useState<Record<string, boolean>>({});
  const setReady = (f: (r: Record<string, boolean>) => Record<string, boolean>) =>
    setReadyState((r) => {
      const next = f(r);
      writeLocal(READY_KEY(teamId), JSON.stringify(next));
      return next;
    });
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
  const qList = kit?.question_list ?? [];
  const saveList = (rows: QuestionRow[]) => run("save_question_list", { questions: rows.map(({ text, ask, asked, note }) => ({ text, ask, asked, note })) });
  const cardText = (id: string) => cards.find((c) => c.item_id === id)?.text ?? "";
  const lastTime = selected.map((id) => history?.past_decisions.find((d) => d.issue_focus === id)).filter((d): d is NonNullable<typeof d> => Boolean(d));

  // A kit that already exists opens on "Check the kit" (once per team, so the manager can still go back to part 1).
  const hasDraft = Boolean(draft);
  useEffect(() => {
    if (!hasDraft) return;
    // "Back to the kit" from steps 3 and 4 comes back to "Get ready" (?part=3)
    const back = new URLSearchParams(window.location.search).get("part") === "3";
    const id = requestAnimationFrame(() => setPart((p) => (back ? 3 : p === 1 ? 2 : p)));
    return () => cancelAnimationFrame(id);
  }, [hasDraft, teamId]);

  // The meeting date chosen here becomes the default date in step 5 (kept in this browser), and the "Get ready" ticks
  useEffect(() => {
    const id = requestAnimationFrame(() => {
      setMeetingDate(readLocal(MEETING_DATE_KEY(teamId)));
      try {
        setReadyState(JSON.parse(readLocal(READY_KEY(teamId)) || "{}"));
      } catch {
        setReadyState({});
      }
    });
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
  // ↻ at the top of a part opens pick mode: a box on every row; "Regenerate N" redoes the ticked ones (index -1 is
  // Gallup guidance's goal line, its own part), "All" the whole part
  const [chosen, setChosen] = useState<number[]>([]);
  const [picking, setPicking] = useState(false);
  const can = !readOnly && Boolean(draft);
  const pick: Pick = can && picking
    ? { on: (i) => chosen.includes(i), toggle: (i) => setChosen((c) => (c.includes(i) ? c.filter((x) => x !== i) : [...c, i])) }
    : null;
  const stopPicking = () => {
    setPicking(false);
    setChosen([]);
  };
  const setAsk = (text: string, on: boolean) => saveList(qList.map((q) => (q.text === text ? { ...q, ask: on } : q)));
  const ask: Ask = draft
    ? {
        removed: (text) => qList.some((q) => q.text === text && !q.ask),
        remove: (text) => setAsk(text, false),
        putBack: (text) => setAsk(text, true),
        edit: (state?.cycle.stage ?? 0) <= 3 && !readOnly && !picking,
      }
    : null;
  const regenerate = async (part: string, all = false) => {
    const rows = chosen.filter((i) => i >= 0);
    let ok = true;
    if (all || chosen.includes(-1)) ok = Boolean((await run("regenerate_kit_part", { part: "goal_framing" }))?.ok) && ok;
    if (all || rows.length) ok = Boolean((await run("regenerate_kit_part", all ? { part } : { part, indexes: rows }))?.ok) && ok;
    if (ok) stopPicking();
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
        <AgendaList
          draft={draft}
          pick={pick}
          goal={state?.goal?.label ?? null}
          edit={
            can
              ? {
                  move: (i, to) => run("move_agenda_part", { index: i, to }),
                  busy: pending === "move_agenda_part" || pending === "regenerate_kit_part",
                }
              : null
          }
        />
      ) : (
        <Empty title={m("EMPTY_STEP_2")}>Minutes per part, the strength first.</Empty>
      ),
    },
    {
      name: "Questions to ask",
      part: "questions_to_explore",
      hint: draft ? String(draft.questions_to_explore.filter((q) => !repeatsItem(q, cardText) && !ask?.removed(q.text)).length + draft.questions_from_team.filter((q) => !ask?.removed(q)).length) : "",
      body: (
        <>
          <Audience who="team" />
          {draft?.questions_to_explore.length ? (
            <Questions draft={draft} list={draft.questions_to_explore} pick={pick} ask={ask} />
          ) : (
            <Empty title="No questions yet.">
              {(draft?.kit_source ?? draft?.source) === "fallback"
                ? fallbackNote
                : "Questions for the selected topics appear here as an AI draft once the kit is created."}
            </Empty>
          )}
          <h4 className="mt-6 font-semibold">Questions from the team</h4>
          {draft?.questions_from_team.length ? (
            <ul className="mt-2 space-y-2">
              {draft.questions_from_team.filter((q) => !ask?.removed(q)).map((q) => (
                <li key={q} className="group flex items-start gap-3 rounded-lg border border-line bg-surface p-4 text-[1.0625rem]">
                  <span className="flex-1">{q}</span>
                  <RemoveButton ask={ask} text={q} />
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-1 text-muted">None yet.</p>
          )}
          {draft && <Removed ask={ask} texts={[...draft.questions_to_explore.map((q) => q.text), ...draft.questions_from_team]} />}
        </>
      ),
    },
    // SPEC 6.6: "For you, before" only when a ticked item is manager-driven (the kit's self_reflection is not empty)
    ...((draft ? draft.self_reflection.length > 0 : managerDriven.length > 0)
      ? [
          {
            name: "For you, before",
            part: "self_reflection",
            hint: draft ? String(draft.self_reflection.filter((q) => !repeatsItem(q, cardText)).length) : managerDriven.map((c) => c.item_id).join(", "),
            body: draft ? (
              <>
                <Audience who="you" />
                <Questions draft={draft} list={draft.self_reflection} pick={pick} />
                {/* a chosen topic with nothing here says why, so it never looks like missing data */}
                {kitTopics
                  .filter((id) => !draft.self_reflection.some((q) => q.item_id === id))
                  .map((id) => (
                    <section key={id} className="mt-7">
                      <h4 className="mb-3 flex items-start gap-3 border-b-2 border-ink pb-2">
                        <QPill id={id} size="sm" />
                        <span className="text-muted">{cardText(id)}</span>
                      </h4>
                      <p className="rounded-lg border border-dashed border-line bg-soft px-4 py-3 text-muted">
                        No prep needed: the whole team talks this one through.
                      </p>
                    </section>
                  ))}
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
      hint: String((draft ? lastTimeRows.length + draft.carryovers.length : lastTime.length) || ""),
      body: draft ? (
        lastTimeRows.length || draft.carryovers.length ? (
          <>
          <ul className="space-y-4">
            {draft.carryovers.map((c) => (
              <li key={`carry-${c.commitment_id}`}>
                <p className="flex items-center gap-2 font-semibold">
                  <QPill id={c.item_id} size="sm" /> <span className="font-normal text-muted">Still open · {c.progress.replace("_", " ")}</span>
                </p>
                <p className="mt-1">{c.text}</p>
              </li>
            ))}
            {lastTimeRows.map((row, i) => (
              <LastTimeItem key={i} row={row} pick={pick} i={i} ask={ask} />
            ))}
          </ul>
          <Removed ask={ask} texts={lastTimeRows.flatMap((r) => (r.follow_up ? [r.follow_up.text] : []))} />
          </>
        ) : (
          <Empty title={`First time on ${kitTopics.join(", ")}`}>
            The team has no earlier decision or commitment on these topics, so there is nothing to follow up yet.
          </Empty>
        )
      ) : lastTime.length ? (
        <ul className="space-y-4">
          {lastTime.map((d) => (
            <li key={d.decision_id}>
              <p className="flex items-center gap-2 font-semibold">
                <QPill id={d.issue_focus} size="sm" /> {d.decision_date}
              </p>
              <p className="mt-1">{d.intervention}</p>
              <p className="t-small mt-1 text-muted">{d.notes}</p>
            </li>
          ))}
        </ul>
      ) : (
        <Empty title={`First time on ${kitTopics.join(", ")}`}>
            The team has no earlier decision or commitment on these topics, so there is nothing to follow up yet.
          </Empty>
      ),
    },
    {
      name: "Gallup guidance",
      part: "guidance",
      hint: draft ? String(draft.guidance.length + (draft.goal_framing ? 1 : 0)) : "",
      body:
        draft && (draft.guidance.length || draft.goal_framing) ? (
          // one card per guidance line, in order; the text large with its key words marked, its source a quiet chip
          <GuidanceList
            draft={draft}
            goal={state?.goal?.label}
            pick={pick}
          />
        ) : (
          <p className="text-muted">
            {(draft?.kit_source ?? draft?.source) === "fallback"
              ? fallbackNote
              : draft
                ? "No verified Gallup source matched these topics, so this kit has no Gallup guidance. Its questions are marked “Written by the app”."
                : "Quotes with their source appear here once the kit is created."}
          </p>
        ),
    },
  ];
  const tabIndex = Math.min(tab, tabs.length - 1);

  const bars: Record<Part, React.ReactNode> = {
    1: readOnly ? (
      <ActionBar label="Choose topics" next="The kit stays as it was used">
        <Button variant="primary" icon="arrow" onClick={() => setPart(2)}>
          See the kit
        </Button>
      </ActionBar>
    ) : (
      <ActionBar label="Choose topics" next="Pick the topics, then create the kit">
        <Button variant="primary" icon="arrow" busy={pending === "generate_kit"} busyLabel="Creating the kit…" onClick={createKit}>
          Create the kit
        </Button>
      </ActionBar>
    ),
    2: (
      <ActionBar label="Check the kit" next="Check each part, then continue">
        <Button variant="dark" onClick={() => setPart(1)}>
          Back
        </Button>
        <Button variant="primary" icon="arrow" onClick={() => setPart(3)}>
          The kit looks right
        </Button>
      </ActionBar>
    ),
    3: (
      // say plainly that the meeting comes next and the button is for after it (a review found "record it" read as now)
      <ActionBar label="Get ready" next="Next, hold the meeting with your team">
        <Button variant="dark" onClick={() => setPart(2)}>
          Back to the kit
        </Button>
        <ButtonLink href="/meeting" variant="primary" icon="arrow">
          Meeting held? Record it
        </ButtonLink>
      </ActionBar>
    ),
  };

  if (!flow.open) return <LockedStep screen={2} title="Plan the meeting" />;
  return (
    <Page wide bar={bars[part]}>
      {pending === "generate_kit" && <BusyScreen text="Creating the kit…" />}
      {pending === "regenerate_kit_part" && <BusyScreen text="Regenerating…" />}
      {draft && presenting && <MeetingMode draft={draft} questions={kit?.question_list ?? []} onClose={() => setPresenting(false)} />}
      {draft && previewing && (
        <KitPreview onClose={() => setPreviewing(false)}>
          <PrintKit draft={draft} questions={kit?.question_list ?? []} team={state?.team.team_name ?? ""} goal={state?.goal?.label ?? null} date={meetingDate} />
        </KitPreview>
      )}
      <div className="no-print space-y-6">
        <PageHeader step={2} title="Plan the meeting" />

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
        <PartTabs
          label="Parts of planning the meeting"
          parts={PARTS.map((p) => ({ name: p.name, done: p.n < part }))}
          active={part - 1}
          onSelect={(i) => setPart((i + 1) as Part)}
        />

        {part === 1 && (
          <Card className="p-6">
            {/* user request 2026-11-17: a clear title, and the instruction as a small chip beside it instead of a grey line */}
            <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
              <h2 className="text-[1.5rem] font-semibold leading-tight">What should the meeting cover?</h2>
              <span className="t-small flex items-center gap-1.5 text-muted">
                <span className="h-2 w-2 rounded-full bg-opp-bar" aria-hidden />
                Select one or two opportunities
              </span>
            </div>
            {cards.length === 0 ? (
              <div className="mt-4">
                <Empty title="Set a business goal in Read the results to see this cycle’s three items." />
              </div>
            ) : (
              <div className="mt-4 grid gap-4 md:grid-cols-3">
                {cards.map((c) => {
                  const isStrength = c.role === "strength";
                  const on = selected.includes(c.item_id);
                  return (
                    // the original card, in step 1's colours and type (green strength, amber opportunity)
                    // the hint ("Start with what works." …) shows on hover or keyboard focus, not as grey text
                    <label
                      key={c.item_id}
                      className={`group relative flex cursor-pointer gap-3 rounded-[10px] p-4 ${
                        on ? (isStrength ? "border-2 border-brand bg-rise-bg/50" : "border-2 border-opp-bar bg-fall-bg/50") : "border border-line"
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={on}
                        disabled={readOnly}
                        onChange={() =>
                          isStrength ? setWithStrength(!on) : setTicked(on ? opportunities.filter((x) => x !== c.item_id) : [...opportunities, c.item_id])
                        }
                        aria-describedby={`hint-${c.item_id}`}
                        className={`mt-1 h-5 min-h-0 w-5 shrink-0 ${isStrength ? "accent-[var(--brand)]" : "accent-[var(--opp-bar)]"}`}
                      />
                      <span
                        aria-hidden
                        className="absolute right-3 top-3 flex h-5 w-5 items-center justify-center rounded-full border border-ink/40 text-[0.75rem] text-muted group-hover:border-ink group-hover:text-ink"
                      >
                        i
                      </span>
                      <span
                        id={`hint-${c.item_id}`}
                        role="tooltip"
                        className="pointer-events-none absolute inset-x-3 top-0 z-10 -translate-y-[calc(100%+8px)] rounded-lg bg-ink px-3 py-2 text-white opacity-0 shadow-lg transition-opacity duration-150 group-hover:opacity-100 group-focus-within:opacity-100"
                      >
                        {topicHint(c, prevYear)}
                        <span className="absolute -bottom-1.5 right-4 h-3 w-3 rotate-45 bg-ink" aria-hidden />
                      </span>
                      <span>
                        <span className="flex items-center gap-2">
                          <QPill id={c.item_id} role={c.role as "strength" | "opportunity"} />
                          <span className={`t-small ${ROLE_TEXT[c.role as "strength" | "opportunity"]}`}>{isStrength ? "Strength · opens the meeting" : "Opportunity"}</span>
                        </span>
                        <span className="mt-2 block pr-4 text-[1.0625rem] leading-relaxed">{c.text}</span>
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
              <h2 className="min-w-0 flex-1 text-[1.5rem] font-semibold leading-tight">Check the kit</h2>
              <span className="t-small flex items-center gap-2 self-center text-muted">
                {(draft?.kit_source ?? draft?.source) === "model" ? (
                  <>
                    <span className="rounded-full bg-chip px-2 py-0.5">AI draft</span>
                    <Feedback kind="kit" onBad={readOnly ? undefined : createKit} badLabel="Write the kit again" onUndo={() => run("restore_draft", { kind: "kit" })} />
                  </>
                ) : draft ? (
                  <Tag>Template</Tag>
                ) : null}
                {!draft && "No kit yet"}
              </span>
              {!readOnly && (
                <button
                  type="button"
                  onClick={createKit}
                  disabled={pending === "generate_kit"}
                  aria-label="All: regenerate the whole kit"
                  title="Regenerate the whole kit"
                  className="press flex h-10 cursor-pointer items-center gap-2 rounded-lg border border-line px-3 font-semibold text-action hover:bg-tint disabled:cursor-wait disabled:opacity-60"
                >
                  <RedoIcon />
                  All
                </button>
              )}
            </div>
            <div className="mt-5 grid gap-5 md:grid-cols-[220px_1fr]">
              <div role="tablist" aria-orientation="vertical" className="flex flex-col gap-2">
                {/* the agenda is the meeting's schedule; the tabs under the rule are what goes into it */}
                {tabs.map((t, i) => (
                  <button
                    key={t.name}
                    type="button"
                    role="tab"
                    aria-selected={tabIndex === i}
                    onClick={() => {
                      setTab(i);
                      setSeen((v) => (v.includes(tabs[tabIndex].name) ? v : [...v, tabs[tabIndex].name]));
                      stopPicking();
                    }}
                    className={`press cursor-pointer rounded-lg px-4 py-2.5 text-left ${i === 0 ? "relative mb-5 py-3.5 after:absolute after:-bottom-[0.7rem] after:left-0 after:right-0 after:h-px after:bg-ink/25" : ""} ${tabIndex === i ? "border-l-4 border-brand bg-tint" : i === 0 ? "border border-ink/40 bg-surface hover:bg-soft" : "bg-soft hover:bg-chip"}`}
                  >
                    <span className="flex items-center gap-2">
                      <span className="flex-1 font-semibold">{t.name}</span>
                      {t.hint && <span className="t-small rounded-full bg-surface px-2 tabular-nums text-muted">{t.hint}</span>}
                      {/* checked once opened (the one on screen counts), so it is clear what is left to look at */}
                      {(seen.includes(t.name) || tabIndex === i) && (
                        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand text-white" aria-label="Checked">
                          <CheckIcon size={11} />
                        </span>
                      )}
                    </span>
                  </button>
                ))}
              </div>
              <div role="tabpanel">
                <div className="mb-3 flex flex-wrap items-center gap-3">
                  <h3 className="t-section">{tabs[tabIndex].name}</h3>
                  {can && tabs[tabIndex].part &&
                    (picking ? (
                      <span className="t-small ml-auto flex flex-wrap items-center gap-2">
                        <span className="text-muted">Select what to regenerate</span>
                        <Button variant="outline" onClick={stopPicking}>
                          Cancel
                        </Button>
                        <Button variant="outline" busy={pending === "regenerate_kit_part"} busyLabel="…" onClick={() => regenerate(tabs[tabIndex].part!, true)}>
                          All
                        </Button>
                        <Button variant="outline" busy={pending === "regenerate_kit_part"} busyLabel="Regenerating…" onClick={() => (chosen.length ? regenerate(tabs[tabIndex].part!) : undefined)}>
                          Regenerate {chosen.length || ""}
                        </Button>
                      </span>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setPicking(true)}
                        aria-label="Choose what to regenerate"
                        title="Choose what to regenerate"
                        className="press ml-auto flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-action hover:bg-tint"
                      >
                        <RedoIcon />
                      </button>
                    ))}
                </div>
                {tabs[tabIndex].body}
              </div>
            </div>
            {feedback}
          </Card>
        )}

        {part === 3 && (
          <Card className="p-6">
            <h2 className="mb-2 text-[1.5rem] font-semibold leading-tight">Get ready for the meeting</h2>
            <ul>
              {/* done once a date is picked: no separate tick to remember */}
              <ReadyCheck
                on={Boolean(meetingDate)}
                toggle={() => undefined}
                title="Pick the meeting date"
                aside={<DateField label="Meeting date" value={meetingDate} min={tomorrow(state?.demo_today)} onChange={pickDate} className="min-h-11" />}
              />
              {/* optional steps 3 and 4 (SPEC 15.2): ticked once done there */}
              <ReadyCheck
                on={Boolean(state?.cycle.invite_sent_on)}
                toggle={() => undefined}
                title="Invite the team"
                optional
                text={state?.cycle.invite_sent_on ? `Sent on ${state.cycle.invite_sent_on}` : undefined}
                aside={<ButtonLink href="/invite">{state?.cycle.invite_sent_on ? "See replies" : "Invite the team"}</ButtonLink>}
              />
              <ReadyCheck
                on={Boolean(state?.cycle.form_opened_on)}
                toggle={() => undefined}
                title="Ask the team for questions"
                optional
                text={state?.cycle.form_opened_on ? "The form is open" : undefined}
                aside={<ButtonLink href="/input">{state?.cycle.form_opened_on ? "See answers" : "Gather input"}</ButtonLink>}
              />
              <ReadyCheck
                on={Boolean(ready.print)}
                toggle={() => setReady((r) => ({ ...r, print: !r.print }))}
                title="Share the kit: a PDF, or on screen"
                optional
                aside={
                  // buttons are never disabled (SPEC 5.3.2): without a kit, this one goes back to create it
                  draft ? (
                    <span className="flex gap-2">
                      <Button
                        variant="outline"
                        onClick={() => {
                          setReady((r) => ({ ...r, print: true }));
                          setPreviewing(true);
                        }}
                      >
                        Preview &amp; save PDF
                      </Button>
                      <Button
                        variant="outline"
                        onClick={() => {
                          setReady((r) => ({ ...r, print: true }));
                          setPresenting(true);
                        }}
                      >
                        Present
                      </Button>
                    </span>
                  ) : (
                    <Button variant="outline" onClick={() => setPart(1)}>
                      Create the kit first
                    </Button>
                  )
                }
              />
            </ul>
          </Card>
        )}
        {part === 3 && draft && (
          <RunSheet
            draft={draft}
            questions={qList}
            date={meetingDate}
            onChange={(t) => {
              setTab(t);
              setPart(2);
            }}
          />
        )}
      </div>
    </Page>
  );
}
