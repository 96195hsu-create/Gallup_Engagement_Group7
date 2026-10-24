"use client";

import { useEffect, useState } from "react";
import { DateField } from "@/components/DateField";
import { ActionBar, Button, ButtonLink, Card, CheckIcon, Empty, Note, Page, PageHeader, QPill } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api, type CardRow } from "@/lib/api";
import { MEETING_DATE_KEY, readLocal, writeLocal } from "@/lib/local";
import { unsigned, year } from "@/lib/format";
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
  const scores = useData(api.scores);
  const history = useData(api.history);
  const { run, feedback, pending } = useAction();
  const cards = (state?.cycle.step ?? 0) >= 1 ? results?.cards ?? [] : [];
  const [part, setPart] = useState<Part>(1);
  // SPEC v1.7 6.6 Step 2: the strength is always included and discussed first; the manager ticks one or two
  // opportunities (recommended one; the first is ticked by default)
  const [ticked, setTicked] = useState<string[] | null>(null);
  const [minutes, setMinutes] = useState(30);
  const [tab, setTab] = useState(0);
  const [ready, setReady] = useState<Record<string, boolean>>({});
  const [meetingDate, setMeetingDate] = useState("");
  const strength = cards.find((c) => c.role === "strength");
  const opps = cards.filter((c) => c.role !== "strength");
  const opportunities = ticked ?? opps.slice(0, 1).map((c) => c.item_id);
  const selected = [...(strength ? [strength.item_id] : []), ...opportunities];
  const prevYear = scores && scores.years.length > 1 ? year(scores.years[scores.years.length - 2].survey_id) : null;
  const managerDriven = cards.filter((c) => selected.includes(c.item_id) && c.manager_driven);
  const lastTime = selected
    .map((id) => history?.past_decisions.find((d) => d.issue_focus === id))
    .filter((d): d is NonNullable<typeof d> => Boolean(d));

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
    const r = await run("generate_kit", { opportunities, minutes });
    if (r?.ok) setPart(2);
  }

  const tabs = [
    { name: "Agenda", hint: `${minutes} min`, body: <Empty title={m("EMPTY_STEP_2")}>Minutes per part · every line editable</Empty> },
    { name: "Questions to ask", hint: "From the kit", body: <Empty title="No questions yet.">Project-authored questions for each topic appear here as an AI draft once the kit is created.</Empty> },
    {
      name: "For you, before",
      hint: managerDriven.length ? `${managerDriven.map((c) => c.item_id).join(", ")}` : "None this time",
      body: managerDriven.length ? (
        <p>
          {managerDriven.map((c) => c.item_id).join(" and ")} depend most on you. A few questions to think about first.
        </p>
      ) : (
        <p className="text-muted">None of the topics depends mainly on you as manager.</p>
      ),
    },
    {
      name: lastTime.length ? `Last time on ${lastTime.map((d) => d.issue_focus).join(", ")}` : "Last time",
      hint: lastTime.length ? "Earlier decisions" : "Nothing earlier",
      body: lastTime.length ? (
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
    { name: "Gallup guidance", hint: "Sources", body: <p className="text-muted">Quotes with their source appear here once the kit is created.</p> },
  ];

  const bars: Record<Part, React.ReactNode> = {
    1: (
      <ActionBar label="Step 1 of 3" next="Pick the topics, then create the kit">
        <Button variant="primary" icon="arrow" busy={pending === "generate_kit"} busyLabel="Creating the kit…" onClick={createKit}>
          Create the kit
        </Button>
      </ActionBar>
    ),
    2: (
      <ActionBar label="Step 2 of 3" next="Check each part, then continue">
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

  return (
    <Page wide bar={bars[part]}>
      <PageHeader step={2} title="Plan the meeting">
        Three short steps. Nothing is sent to the team.
      </PageHeader>

      <Stepper part={part} setPart={setPart} />

      {part === 1 && (
        <Card className="p-6">
          <h2 className="t-section">What should the meeting cover?</h2>
          <p className="t-small mt-1 text-muted">The strength is always included. Tick one or two opportunities (one is usually enough).</p>
          {cards.length === 0 ? (
            <div className="mt-4">
              <Empty title="Set a business goal in step 1 to see this cycle’s three items." />
            </div>
          ) : (
            <div className="mt-4 grid gap-4 md:grid-cols-3">
              {cards.map((c) => {
                const always = c.role === "strength";
                const on = selected.includes(c.item_id);
                return (
                  <label key={c.item_id} className={`flex gap-3 rounded-[10px] p-4 ${always ? "" : "cursor-pointer"} ${on ? "border-2 border-brand bg-tint/40" : "border border-line"}`}>
                    {always ? (
                      <span className="mt-0.5 shrink-0 font-bold text-action" aria-hidden>
                        ✓
                      </span>
                    ) : (
                      <input
                        type="checkbox"
                        checked={on}
                        onChange={() => setTicked(on ? opportunities.filter((x) => x !== c.item_id) : [...opportunities, c.item_id])}
                        className="mt-1 h-5 min-h-0 w-5 shrink-0 accent-[var(--brand)]"
                      />
                    )}
                    <span>
                      <span className="flex items-center gap-2">
                        <QPill id={c.item_id} decline={c.decline} rise={c.role === "strength"} />
                        <span className="t-small text-muted">{always ? "Strength · always included, discussed first" : "Opportunity"}</span>
                      </span>
                      <span className="voice mt-2 block text-[1.0625rem] leading-snug">{c.text}</span>
                      <span className="t-small mt-1 block text-muted">{topicHint(c, prevYear)}</span>
                    </span>
                  </label>
                );
              })}
            </div>
          )}
          <label className="mt-5 flex items-center gap-3">
            Meeting length
            <select value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} className="px-3 font-semibold">
              {[20, 30, 45, 60].map((mins) => (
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
              <p className="mt-1 text-muted">Go through the five parts on the left. Change anything with Edit; changes save when you click Save.</p>
            </div>
            <span className="t-small self-center text-muted">AI draft for {selected.join(", ") || "no topics"}</span>
            <Button busy={pending === "generate_kit"} busyLabel="Regenerating…" onClick={() => run("generate_kit", { opportunities, minutes })}>
              Regenerate
            </Button>
          </div>
          <div className="mt-5 grid gap-5 md:grid-cols-[220px_1fr]">
            <div role="tablist" aria-orientation="vertical" className="flex flex-col gap-2">
              {tabs.map((t, i) => (
                <button
                  key={t.name}
                  type="button"
                  role="tab"
                  aria-selected={tab === i}
                  onClick={() => setTab(i)}
                  className={`press cursor-pointer rounded-lg px-4 py-2.5 text-left ${tab === i ? "border-l-4 border-brand bg-tint" : "bg-soft hover:bg-chip"}`}
                >
                  <span className="block font-semibold">{t.name}</span>
                  <span className="t-small text-muted">{t.hint}</span>
                </button>
              ))}
            </div>
            <div role="tabpanel">
              <h3 className="t-section mb-3">{tabs[tab].name}</h3>
              {tabs[tab].body}
            </div>
          </div>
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
              aside={<DateField label="Meeting date" value={meetingDate} onChange={pickDate} className="min-h-11" />}
            />
            <ReadyCheck
              on={Boolean(ready.print)}
              toggle={() => setReady((r) => ({ ...r, print: !r.print }))}
              title="Print the kit or open it on screen"
              text="Agenda and questions on one page"
              aside={
                <Button variant="outline" onClick={() => window.print()}>
                  Print kit
                </Button>
              }
            />
            <ReadyCheck on={Boolean(ready.notes)} toggle={() => setReady((r) => ({ ...r, notes: !r.notes }))} title="During the meeting, take notes" text="Paper or any document · add them in step 5" />
          </ul>
          <Note>These ticks are only for you; nothing is saved or sent.</Note>
        </Card>
      )}
    </Page>
  );
}
