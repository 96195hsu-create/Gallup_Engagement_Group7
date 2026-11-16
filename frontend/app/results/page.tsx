"use client";

import { GoalPath } from "@/components/GoalPath";
import { Feedback } from "@/components/Feedback";
import { useState } from "react";
import { CycleClosedNote } from "@/components/ManageCycle";
import { ActionBar, BandPill, Button, ButtonLink, Card, ChangeChip, ChevronIcon, Empty, Note, Page, PageHeader, Panel, QPill, TaskCard, TextLink } from "@/components/ui";
import { BarAnchor, RouteMap, type Part } from "@/components/RouteMap";
import { useAction } from "@/components/useAction";
import { api, type CardRow, type Carryover, type ItemRow, type Results } from "@/lib/api";
import { HREF, currentScreen } from "@/lib/flow";
import { LEVEL_NAME, LEVEL_ORDER, changeKind, splitPercentile, unsigned } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const roleName = (c: CardRow) => (c.role === "strength" ? "Strength" : "Opportunity");

function RolePill({ card }: { card: CardRow }) {
  return (
    <span
      className={`t-small inline-flex shrink-0 rounded-full px-2.5 py-0.5 font-semibold ${
        card.role === "strength" ? "bg-brand text-white" : "bg-fall-bar text-ink"
      }`}
    >
      {roleName(card)}
    </span>
  );
}

/** One picked item: the strength in green, each opportunity in amber ("room to grow", not "bad": UX review item 14;
 *  red is kept for warnings and drops). A drop shows on its change chip. */
function PickCard({ card }: { card: CardRow }) {
  const [pct, band] = splitPercentile(card.percentile_text);
  const strength = card.role === "strength";
  const frame = strength ? "border-2 border-brand bg-rise-bg/40" : "border-2 border-fall-bar bg-fall-bg/40";
  return (
    <article className={`flex flex-col overflow-hidden rounded-[10px] ${frame}`}>
      <span className={`h-1.5 ${strength ? "bg-brand" : "bg-fall-bar"}`} aria-hidden />
      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-center gap-2">
          <RolePill card={card} />
          <span className="ml-auto font-bold">{card.item_id}</span>
        </div>
        <p className="voice mb-5 mt-3 text-[1.125rem] leading-snug">{card.text}</p>
        <div className="mt-auto flex items-end gap-3 border-t border-line pt-3">
          <span className="t-figure">{card.mean}</span>
          <span className="t-small leading-tight">
            <ChangeChip change={card.change} decline={card.decline} />
            <span className="mt-0.5 block">
              <BandPill text={pct} band={band} />
            </span>
          </span>
        </div>
        {/* UX review (step 1 too technical): a plain line here; the detailed reason with its ranks (task 03 A7) is in
            "How were these three picked?" */}
        <p className="t-small mt-3 text-muted">
          {strength ? "Your best item, counting your score and how you compare with other teams." : "One of your two lowest items, on the same two counts."}
        </p>
      </div>
    </article>
  );
}

/** Code-built wording for why each item was picked (ranking order: strength, lowest, second lowest). */
const PLACE = ["Best of 12", "Lowest of 12", "2nd lowest"];
function tieLine(c: CardRow) {
  if (!c.tied_with.length) return null;
  const rule = c.decided_by === "foundational" ? "Q01–Q06 win ties" : "lower number wins ties";
  return `Tied with ${c.tied_with.join(", ")} · ${rule}`;
}

const at = (rank: string | null) => ((Number(rank ?? 1) - 1) / 11) * 100;

/** Why these three, as one ruler: all 12 items rank from best (left, green end) to lowest (right, red end). The
 *  strength is the best combined rank, the opportunities the two lowest. Positions only; the numbers are below. */
function WhyThese({ cards, explanation }: { cards: CardRow[]; explanation?: string | null }) {
  const flagged = cards.some((c) => c.decline);
  return (
    <section className="mt-6 border-t border-line pt-5" aria-label="Why these three">
      <h3 className="font-semibold">Why these three?</h3>

      <div className="relative mx-3 mt-10 mb-12" role="img" aria-label={cards.map((c) => `${c.item_id} overall rank ${c.combined}`).join(", ")}>
        <div className="flex h-3 overflow-hidden rounded-full">
          <span className="w-[18%] bg-rise-bar/70" />
          <span className="flex-1 bg-chip" />
          <span className="w-[24%] bg-fall-bar/70" />
        </div>
        {cards.map((c, i) => {
          const strength = c.role === "strength";
          const below = i === 2; // the two opportunities sit close together: one label above the ruler, one below
          return (
            <span key={c.item_id} className="absolute top-1/2 -translate-x-1/2" style={{ left: `${at(c.combined)}%` }}>
              <span className={`absolute left-1/2 block h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white ${strength ? "bg-brand" : "bg-fall-bar"}`} />
              <span
                className={`t-caption absolute left-1/2 -translate-x-1/2 whitespace-nowrap rounded-full px-2 py-0.5 font-bold ${strength ? "bg-brand text-white" : "bg-fall-bar text-ink"} ${below ? "top-3" : "-top-9"}`}
              >
                {c.item_id}
              </span>
            </span>
          );
        })}
        <span className="t-caption absolute -bottom-9 left-0 font-semibold text-rise">1 · Best</span>
        <span className="t-caption absolute -bottom-9 right-0 font-semibold text-fall">12 · Lowest</span>
      </div>

      <ul className="grid gap-2 md:grid-cols-3">
        {cards.map((c, i) => {
          const strength = c.role === "strength";
          const tie = tieLine(c);
          return (
            <li key={c.item_id} className={`flex items-center gap-3 rounded-lg border-l-4 bg-soft px-3 py-2 ${strength ? "border-brand" : "border-fall-bar"}`}>
              <div className="min-w-0 flex-1">
                <p className="truncate">
                  <span className="font-bold">{c.item_id}</span> {c.label}
                </p>
                <p className={`t-caption font-semibold ${strength ? "text-rise" : "text-fall"}`}>{PLACE[i]}</p>
                <p className="t-caption text-muted tabular-nums">
                  score rank {c.rank_mean} · rank vs other teams {c.rank_pct}
                </p>
                {tie && <p className="t-caption text-muted">{tie}</p>}
                {c.why && <p className="t-caption mt-1 text-muted">{c.why}</p>}
              </div>
              <div className="shrink-0 text-right">
                <p className="text-[1.375rem] font-bold leading-none tabular-nums">{c.combined}</p>
                <p className="t-caption text-muted">overall rank</p>
              </div>
            </li>
          );
        })}
      </ul>
      <p className="t-caption mt-2 text-muted">
        Rank 1 = best of 12 · overall rank = the average of the score rank and the rank vs other teams · the goal{flagged ? " and the drops" : ""} never change the picks.
      </p>
      {explanation && (
        <p className="t-small mt-3 flex flex-wrap items-baseline gap-2">
          <span className="max-w-[80ch]">{explanation}</span>
          <Feedback kind="cards" />
        </p>
      )}
    </section>
  );
}

/** A change in plain text: grey, or red with "drop" when the decline flag is on (the only color in the list). */
function QuietChange({ change, decline = false }: { change: string | null; decline?: boolean }) {
  if (!change || change === "0.00") return <span className="t-small text-muted">{change === "0.00" ? "no change" : "—"}</span>;
  const up = changeKind(change, false) === "rise";
  return (
    <span className={`t-small whitespace-nowrap tabular-nums ${decline ? "font-semibold text-flag" : "text-muted"}`} aria-label={`${up ? "rose" : "fell"} ${unsigned(change)}${decline ? ", decline flag" : ""}`}>
      {up ? "▲" : "▼"} {unsigned(change)}
      {decline && " drop"}
    </span>
  );
}

/** "Overall …" card that expands in place into all 12 items, grouped by level (ui_reference R). */
function AllItems({ items, overall, cards }: { items: ItemRow[]; overall: NonNullable<Results["overall"]>; cards: CardRow[] }) {
  const [open, setOpen] = useState(false); // all 12: a second layer, folded (UX review item 13)
  const role = (id: string) => cards.find((c) => c.item_id === id);
  const row = (it: ItemRow) => (
    <li key={it.item_id} className="grid grid-cols-[52px_1fr_auto_auto_auto] items-center gap-2 border-t border-line py-1.5">
      <QPill id={it.item_id} rise={role(it.item_id)?.role === "strength"} decline={role(it.item_id)?.role === "opportunity"} size="sm" />
      <span className="leading-tight">
        {it.label}
        {role(it.item_id) && <span className="t-caption block text-muted">{roleName(role(it.item_id)!)}</span>}
      </span>
      <span className="font-semibold">{it.mean}</span>
      <QuietChange change={it.change} decline={it.decline} />
      <span className="t-small whitespace-nowrap text-right text-muted">{splitPercentile(it.percentile_text).join(" ")}</span>
    </li>
  );
  const group = (l: string) => (
    <div key={l}>
      <p className="t-small mb-1 mt-3 text-muted">{LEVEL_NAME[l]}</p>
      <ul>{items.filter((i) => i.level === l).map(row)}</ul>
    </div>
  );
  return (
    <Card className="p-6">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-[1.125rem] font-semibold">Overall {overall.mean}</span>
        <QuietChange change={overall.change} />
        <span className="t-small text-muted">{splitPercentile(overall.percentile_text)[0]} percentile among teams in this company · Synthetic Benchmark</span>
        <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="ml-auto flex min-h-8 cursor-pointer items-center gap-1.5 rounded px-1 font-semibold text-action hover:bg-tint">
          <ChevronIcon className={open ? "rotate-90" : ""} />
          {open ? "Hide the 12 items" : "Show all 12 items"}
        </button>
      </div>
      {open && (
        <div className="mt-2 grid gap-x-8 md:grid-cols-2">
          <div>{LEVEL_ORDER.slice(0, 2).map(group)}</div>
          <div>{LEVEL_ORDER.slice(2).map(group)}</div>
        </div>
      )}
      <Note>
        Change since the last survey · trends in <TextLink href="/scores">Score record</TextLink>
      </Note>
    </Card>
  );
}

/** Step 1 of 7 (SPEC steps 0 and 1): set the goal, read the three picks. */
const STATUS_TEXT: Record<string, string> = { not_started: "Not started", in_progress: "In progress", done: "Done" };
const CHOICE_TEXT: Record<Carryover["choice"], string> = { bring: "Bring into this cycle", close_with_reason: "Closed", decide_later: "Decide later" };

/** "Still open from Cycle n" (SPEC 5.2 Carry-over choice, 6.6 step 1): unfinished commitments of the last cycle.
 *  Nothing is brought until the manager chooses; "Bring" puts it in the kit's "Last time" and the meeting draft. */
function StillOpen() {
  const data = useData(api.carryovers);
  const { run, feedback, pending } = useAction();
  const [closing, setClosing] = useState<number | null>(null);
  const [reason, setReason] = useState("");
  const rows = data?.carryovers ?? [];
  if (!rows.length) return null;
  const choose = async (row: Carryover, choice: Carryover["choice"], why?: string) => {
    const r = await run("carryover_choice", { carryover_id: row.carryover_id, choice, reason: why });
    if (r?.ok) {
      setClosing(null);
      setReason("");
    }
  };
  return (
    <Panel
      title={`Still open from ${rows[0].from_label}`}
      aside={rows.some((r) => r.choice === "decide_later") && data?.editable ? <span className="t-small rounded-full bg-tint px-2.5 py-0.5 font-semibold text-action">Choose for each</span> : undefined}
    >
      <p className="t-small mb-3 text-muted">Unfinished commitments from the last cycle. Bring the ones the team still wants; nothing comes along until you choose.</p>
      <ul className="space-y-2">
        {rows.map((r) => (
          <li key={r.carryover_id} className="rounded-lg border border-line p-3">
            <p className="flex flex-wrap items-center gap-2">
              <QPill id={r.item_id} size="sm" />
              <span className="font-semibold">{r.text}</span>
              <span className="t-small text-muted">· {STATUS_TEXT[r.status] ?? r.status}</span>
            </p>
            <p className="t-small mt-1">
              Now: <span className="font-semibold">{CHOICE_TEXT[r.choice]}</span>
              {r.reason ? ` · ${r.reason}` : ""}
            </p>
            {data?.editable && (
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <Button variant={r.choice === "bring" ? "primary" : "outline"} busy={pending === "carryover_choice"} onClick={() => choose(r, "bring")}>
                  Bring it
                </Button>
                <Button variant="outline" onClick={() => setClosing(closing === r.carryover_id ? null : r.carryover_id)}>
                  Close it
                </Button>
                <Button variant="outline" onClick={() => choose(r, "decide_later")}>
                  Decide later
                </Button>
                {closing === r.carryover_id && (
                  <span className="flex flex-wrap items-center gap-2">
                    <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Why close it?" aria-label="Reason for closing" className="min-h-10 w-56 px-3" />
                    <Button variant="dark" onClick={() => choose(r, "close_with_reason", reason)}>
                      Close with this reason
                    </Button>
                  </span>
                )}
              </div>
            )}
          </li>
        ))}
      </ul>
      {feedback}
    </Panel>
  );
}

export default function ResultsPage() {
  const { state, m } = useTeam();
  const results = useData(api.results);
  const { run, feedback, pending } = useAction();
  const [metric, setMetric] = useState("");
  const [editing, setEditing] = useState(false); // "Change goal" opened the dropdown again
  const changing = Boolean(state?.goal && metric && metric !== state.goal.metric_id);
  const stopEditing = () => {
    setMetric("");
    setEditing(false);
  };

  async function changeGoal(same: boolean) {
    const r = await run("change_goal", { metric_id: metric, same_discussion: same });
    if (r?.ok) stopEditing();
  }
  const step = state?.cycle.step ?? 0;
  const now = currentScreen(state?.cycle.stage ?? 0);
  const cards = step >= 1 ? results?.cards ?? [] : [];
  const goalSet = Boolean(state?.goal);
  const suggested = goalSet ? null : state?.suggested_goal ?? null;
  const chosen = metric || state?.goal?.metric_id || suggested?.metric_id || "";
  // read the three items while the cycle is at step 1; after that they are done
  const itemsState = (state?.cycle.stage ?? 0) > 1 ? "done" : goalSet ? "now" : "todo";
  const carry = useData(api.carryovers);
  const waiting = (carry?.carryovers ?? []).length > 0;
  const parts: Part[] = [
    ...(waiting
      ? [{ id: "part-still-open", icon: "history", title: "Still open", state: carry?.carryovers.some((c) => c.choice === "decide_later") && carry.editable ? "now" : "done" } as Part]
      : []),
    { id: "part-goal", icon: "goal", title: "Business goal", state: goalSet && !editing ? "done" : "now" },
    { id: "part-items", icon: "cards", title: "Three items", state: itemsState },
    { id: "part-next", icon: "next", title: now > 2 ? `Go to step ${now} ↓` : "Plan the meeting ↓", state: goalSet ? "now" : "todo" },
  ];

  return (
    <Page
      bar={
        <ActionBar next={now > 2 ? "This step is done. Carry on where the cycle is." : "Pick the topics and get an agenda and questions"}>
          <ButtonLink href={now > 2 ? HREF[now] : "/kit"} variant="primary" icon="arrow">
            {now > 2 ? `Go to step ${now}` : "Plan the meeting"}
          </ButtonLink>
        </ActionBar>
      }
    >
      <PageHeader step={1} title="Read your results">
        Two things to do here, then move on.
      </PageHeader>
      <GoalPath goal={state?.goal?.label} items={cards} />
      <CycleClosedNote />

      {state?.new_survey_notice && (
        <p className="t-small rounded-lg bg-fall-bg px-4 py-3 text-fall" role="status">
          {state.new_survey_notice}
        </p>
      )}

      <RouteMap label="Parts of this step" parts={parts} />

      <div id="part-still-open" className="scroll-mt-24">
        <StillOpen />
      </div>

      <TaskCard n={1} id="part-goal" title="Choose this cycle’s business goal" status={goalSet && !editing ? "done" : "now"}>
        {state?.goal && !editing ? (
          // Set: show the goal plainly, with one obvious way to change it.
          <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
            <p className="text-[1.25rem] font-semibold">{state.goal.label}</p>
            <p className="text-[1.0625rem]">
              Starting value <span className="font-bold">{state.goal.baseline ?? "—"}</span>
            </p>
            <Button variant="outline" onClick={() => setEditing(true)}>
              Change goal
            </Button>
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-4">
            <label className="flex w-full flex-col gap-1 sm:w-auto">
              <span className="sr-only">Business goal</span>
              <select
                autoFocus={editing}
                value={chosen}
                onChange={(e) => setMetric(e.target.value)}
                className="min-h-12 w-full border-2 border-brand px-4 text-[1.0625rem] font-semibold sm:w-auto sm:min-w-[280px]"
              >
                <option value="">Choose a metric…</option>
                {/* SPEC v1.7 2.2: all eight metrics; ones without data are grey and can't be chosen (AGENTS rule 5 exception) */}
                {state?.metrics.map((k) => (
                  <option key={k.metric_id} value={k.metric_id} disabled={!k.available}>
                    {k.available ? k.label : `${k.label} — ${k.note}`}
                  </option>
                ))}
              </select>
            </label>
            {!goalSet && (
              <Button variant="outline" busy={pending === "set_goal"} busyLabel="Setting goal…" onClick={() => run("set_goal", { metric_id: chosen || null })}>
                {suggested && chosen === suggested.metric_id ? "Use this goal" : "Set goal"}
              </Button>
            )}
            {!goalSet && suggested && chosen === suggested.metric_id && (
              <p className="t-small basis-full text-muted">{suggested.reason}</p>
            )}
            {editing && (
              <button type="button" onClick={stopEditing} className="cursor-pointer text-muted underline hover:text-ink">
                Cancel, keep {state?.goal?.label.toLowerCase()}
              </button>
            )}
          </div>
        )}
        {editing && !changing && <p className="t-small mt-3 text-muted">Pick a different metric.</p>}
        {changing && (
          <div className="settle mt-4 rounded-lg border border-line bg-soft p-4" role="group" aria-label="Change goal">
            <p>{m("SAME_DISCUSSION_QUESTION")}</p>
            <div className="mt-3 flex flex-wrap gap-3">
              <Button variant="outline" busy={pending === "change_goal"} busyLabel="Changing…" onClick={() => changeGoal(true)}>
                Yes, same discussion
              </Button>
              <Button busy={pending === "change_goal"} busyLabel="Changing…" onClick={() => changeGoal(false)}>
                No, start a new cycle
              </Button>
            </div>
          </div>
        )}
        <Note>The goal doesn’t change the picks.</Note>
        {feedback}
      </TaskCard>

      <TaskCard n={2} id="part-items" title="Read the three items to talk about" status={itemsState}>
        {results?.hidden && <Empty title={results.hidden_message ?? ""} />}
        {results && !results.hidden && cards.length === 0 && (
          <Empty title="The three items appear after you set the goal.">One strength and two opportunities, picked by code from this team’s results.</Empty>
        )}
        {cards.length > 0 && (
          <>
            {results?.cards_notice && (
              <div role="status" className="t-small mb-4 flex flex-wrap items-center gap-3 rounded-lg bg-fall-bg px-4 py-3 text-ink">
                <span className="min-w-0 flex-1">{results.cards_notice} The explanations below are the standard text.</span>
                <Button variant="outline" busy={pending === "redo_cards"} busyLabel="Writing…" onClick={() => run("redo_cards")}>
                  Write the explanations again
                </Button>
              </div>
            )}
            <div className="grid gap-4 md:grid-cols-3">
              {cards.map((c) => (
                <PickCard key={c.item_id} card={c} />
              ))}
            </div>
            {/* UX review item 13: the three cards are the focal point; how they were picked is one click away */}
            <details className="mt-5">
              <summary className="t-small font-semibold text-action">How were these three picked?</summary>
              <WhyThese cards={cards} explanation={results?.explanation} />
            </details>
          </>
        )}
      </TaskCard>

      {results?.overall && results.items && <AllItems items={results.items} overall={results.overall} cards={cards} />}
      <BarAnchor id="part-next" />
    </Page>
  );
}
