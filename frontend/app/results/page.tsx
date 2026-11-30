"use client";

import { Feedback } from "@/components/Feedback";
import { useState } from "react";
import { ActionBar, Button, ButtonLink, Card, ChangeChip, CheckIcon, ChevronIcon, Empty, Page, PageHeader, QPill, TaskCard } from "@/components/ui";
import { BarAnchor } from "@/components/RouteMap";
import { useAction } from "@/components/useAction";
import { api, type CardRow, type Carryover, type ItemRow, type Results } from "@/lib/api";
import { HREF, NAME, currentScreen } from "@/lib/flow";
import { LEVEL_NAME, LEVEL_ORDER } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const roleName = (c: CardRow) => (c.role === "strength" ? "Strength" : "Opportunity");

/** One picked item (user choice 2026-11-17, option A): a white card with a colour bar on the left (green strength,
 *  amber opportunity), the role and number in that colour, the Q12 statement as the main text, then the score and its
 *  change chip (green rise, red drop). No bold. */
function PickCard({ card }: { card: CardRow }) {
  const strength = card.role === "strength";
  return (
    <article className={`flex flex-col rounded-r-[10px] border border-l-[6px] border-line bg-surface p-5 ${strength ? "border-l-brand" : "border-l-opp-bar"}`}>
      <p className={strength ? "text-rise" : "text-opp"}>
        {roleName(card)} · {card.item_id}
      </p>
      <p className="mb-5 mt-2 text-[1.1875rem] leading-relaxed text-ink">{card.text}</p>
      <p className="mt-auto flex items-center gap-3">
        <span className="text-[2.25rem] leading-none tabular-nums">{card.mean}</span>
        <ChangeChip change={card.change} decline={card.decline} large />
      </p>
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
          <span className="w-[24%] bg-flag-bar/70" />
        </div>
        {cards.map((c, i) => {
          const strength = c.role === "strength";
          const below = i === 2; // the two opportunities sit close together: one label above the ruler, one below
          return (
            <span key={c.item_id} className="absolute top-1/2 -translate-x-1/2" style={{ left: `${at(c.combined)}%` }}>
              <span className={`absolute left-1/2 block h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white ${strength ? "bg-brand" : "bg-flag-bar"}`} />
              <span
                className={`t-caption absolute left-1/2 -translate-x-1/2 whitespace-nowrap rounded-full px-2 py-0.5 font-bold ${strength ? "bg-brand text-white" : "bg-flag-bar text-white"} ${below ? "top-3" : "-top-9"}`}
              >
                {c.item_id}
              </span>
            </span>
          );
        })}
        <span className="t-caption absolute -bottom-9 left-0 font-semibold text-rise">1 · Best</span>
        <span className="t-caption absolute -bottom-9 right-0 font-semibold text-flag">12 · Lowest</span>
      </div>

      <ul className="grid gap-2 md:grid-cols-3">
        {cards.map((c, i) => {
          const strength = c.role === "strength";
          const tie = tieLine(c);
          return (
            <li key={c.item_id} className={`flex items-center gap-3 rounded-lg border-l-4 bg-soft px-3 py-2 ${strength ? "border-brand" : "border-flag-bar"}`}>
              <div className="min-w-0 flex-1">
                <p className="truncate">
                  <span className="font-semibold">{c.item_id}</span> {c.label}
                </p>
                <p className={`t-caption font-semibold ${strength ? "text-rise" : "text-flag"}`}>{PLACE[i]}</p>
                <p className="t-caption text-muted tabular-nums">
                  score rank {c.rank_mean} · rank vs other teams {c.rank_pct}
                </p>
                {tie && <p className="t-caption text-muted">{tie}</p>}
                {c.why && <p className="t-caption mt-1 text-muted">{c.why}</p>}
              </div>
              <div className="shrink-0 text-right">
                <p className="t-figure tabular-nums">{c.combined}</p>
                {/* how the rank works: on hover of the "i", not a grey sentence under the list (user) */}
                <p
                  className="t-caption inline-flex cursor-help items-center gap-1 text-muted"
                  title={`Rank 1 = best of 12. Overall rank = the average of the score rank and the rank vs other teams. The goal${flagged ? " and the drops" : ""} never change the picks.`}
                >
                  overall rank
                  <span className="flex h-3.5 w-3.5 items-center justify-center rounded-full border border-muted/60 text-[0.6rem] font-semibold" aria-hidden>
                    i
                  </span>
                </p>
              </div>
            </li>
          );
        })}
      </ul>
      <p className="sr-only">
        Rank 1 = best of 12. Overall rank = the average of the score rank and the rank vs other teams. The goal{flagged ? " and the drops" : ""} never change the picks.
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

/** "Overall …" card that expands in place into all 12 items, grouped by level (ui_reference R). */
function AllItems({ items, overall, cards }: { items: ItemRow[]; overall: NonNullable<Results["overall"]>; cards: CardRow[] }) {
  const [open, setOpen] = useState(false); // all 12: a second layer, folded (UX review item 13)
  const role = (id: string) => cards.find((c) => c.item_id === id);
  // One line per item: id, name, score, change. The three picks stand out on a tinted row; nothing else is coloured
  // except a real drop.
  const row = (it: ItemRow) => {
    const pick = role(it.item_id);
    return (
      // a picked item: a colour bar and its role, the same colours as its card; the number pill stays plain
      <li
        key={it.item_id}
        className={`grid grid-cols-[52px_1fr_3.5rem_6.5rem] items-center gap-3 border-t border-line py-2.5 pr-2 first:border-t-0 ${
          pick ? `border-l-4 pl-2 ${pick.role === "strength" ? "border-l-brand bg-rise-bg/50" : "border-l-opp-bar bg-fall-bg/50"}` : "pl-3"
        }`}
      >
        <QPill id={it.item_id} size="sm" />
        <span className="leading-tight">
          {it.label}
          {pick && <span className="sr-only"> ({roleName(pick)} this cycle)</span>}
        </span>
        <span className="text-right tabular-nums">{it.mean}</span>
        <span className="text-right">
          <ChangeChip change={it.change} decline={it.decline} />
        </span>
      </li>
    );
  };
  const group = (l: string) => (
    <div key={l}>
      <h3 className="mt-7 border-b-2 border-ink pb-1.5 text-[1.0625rem] font-semibold">{LEVEL_NAME[l]}</h3>
      <ul>{items.filter((i) => i.level === l).map(row)}</ul>
    </div>
  );
  return (
    <Card className="p-6">
      <div className="flex flex-wrap items-center gap-3">
        <span className="t-section font-normal">Overall {overall.mean}</span>
        <ChangeChip change={overall.change} />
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
  const [open, setOpen] = useState(false);
  const rows = data?.carryovers ?? [];
  if (!rows.length) return null;
  const choose = async (row: Carryover, choice: Carryover["choice"], why?: string) => {
    const r = await run("carryover_choice", { carryover_id: row.carryover_id, choice, reason: why });
    if (r?.ok) {
      setClosing(null);
      setReason("");
    }
  };
  const counts = (["bring", "close_with_reason", "decide_later"] as const)
    .map((k) => [k, rows.filter((r) => r.choice === k).length] as const)
    .filter(([, n]) => n);
  const LABEL = { bring: "brought in", close_with_reason: "closed", decide_later: "not decided" } as const;
  const TONE = { bring: "bg-tint text-action", close_with_reason: "bg-chip text-ink", decide_later: "bg-fall-bg text-fall" } as const;
  // one line until opened, so the step's own work (the goal and the results) stays in view (user 2026-11-24)
  return (
    <section className="rounded-xl border border-line bg-surface px-4 py-3">
      <div className="flex flex-wrap items-center gap-3">
        <span className="min-w-0 flex-1 font-semibold" title={`Last cycle: ${rows[0].from_label}`}>
          {rows.length === 1 ? "1 commitment" : `${rows.length} commitments`} from last cycle {rows.length === 1 ? "is" : "are"} still open
        </span>
        {counts.map(([k, n]) => (
          <span key={k} className={`t-small rounded-full px-2.5 py-0.5 font-semibold ${TONE[k]}`}>
            {n} {LABEL[k]}
          </span>
        ))}
        <Button variant="outline" onClick={() => setOpen(!open)}>
          {open ? "Close" : data?.editable ? "Keep or close them" : "Show them"}
        </Button>
      </div>
      {open && (
        <ul className="mt-3 divide-y divide-line rounded-lg border border-line">
          {rows.map((r) => (
            <li key={r.carryover_id} className="flex flex-wrap items-center gap-x-3 gap-y-2 px-3 py-2">
              <QPill id={r.item_id} size="sm" />
              <span className="min-w-0 flex-1 truncate font-semibold" title={`${r.text} · ${STATUS_TEXT[r.status] ?? r.status}${r.reason ? ` · ${r.reason}` : ""}`}>
                {r.text}
              </span>
              {data?.editable ? (
                <span className="inline-flex overflow-hidden rounded-full border border-line" role="radiogroup" aria-label={`What to do with: ${r.text}`}>
                  {(
                    [
                      ["bring", "Bring it"],
                      ["close_with_reason", "Close it"],
                      ["decide_later", "Later"],
                    ] as const
                  ).map(([k, label]) => (
                    <button
                      key={k}
                      type="button"
                      role="radio"
                      aria-checked={r.choice === k}
                      onClick={() => (k === "close_with_reason" ? setClosing(r.carryover_id) : choose(r, k))}
                      className={`cursor-pointer px-3 py-1 font-semibold ${r.choice === k ? TONE[k] : "text-muted hover:bg-soft hover:text-ink"}`}
                    >
                      {r.choice === k ? "✓ " : ""}
                      {label}
                    </button>
                  ))}
                </span>
              ) : (
                <span className={`t-small rounded-full px-2.5 py-0.5 font-semibold ${TONE[r.choice]}`}>{CHOICE_TEXT[r.choice]}</span>
              )}
              {closing === r.carryover_id && (
                <span className="flex w-full flex-wrap items-center gap-2">
                  <input autoFocus value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Why close it?" aria-label="Reason for closing" className="min-h-10 w-64 px-3" />
                  <Button variant="outline" busy={pending === "carryover_choice"} onClick={() => choose(r, "close_with_reason", reason)}>
                    Close it
                  </Button>
                  <button type="button" onClick={() => setClosing(null)} className="cursor-pointer px-2 text-muted hover:text-ink hover:underline">
                    Cancel
                  </button>
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
      {feedback}
    </section>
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

  return (
    <Page
      bar={
        <ActionBar next={now > 2 ? "This step is done. Carry on where the cycle is." : "Pick the topics and get an agenda and questions"}>
          <ButtonLink href={now > 2 ? HREF[now] : "/kit"} variant="primary" icon="arrow">
            {now > 2 ? `Go to ${NAME[now]}` : "Plan the meeting"}
          </ButtonLink>
        </ActionBar>
      }
    >
      <PageHeader step={1} title="Read your results" />

      {state?.new_survey_notice && (
        <p className="t-small rounded-lg bg-fall-bg px-4 py-3 text-fall" role="status">
          {state.new_survey_notice}
        </p>
      )}


      <div id="part-still-open" className="scroll-mt-24">
        <StillOpen />
      </div>

      {state?.goal && !editing && !changing ? (
        // Set: one line, like the line above it, so the three items are what the eye lands on (user 2026-11-24)
        <section id="part-goal" className="flex flex-wrap items-center gap-3 rounded-xl border border-line bg-surface px-4 py-3">
          <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand text-white" aria-hidden>
            <CheckIcon />
          </span>
          <span className="flex min-w-0 flex-1 flex-wrap items-baseline gap-x-3">
            <span className="t-small font-semibold text-action">Business goal</span>
            <span className="t-section">{state.goal.label}</span>
            <span className="t-section">{state.goal.baseline ?? "—"}</span>
            <span className="t-small">starting value</span>
          </span>
          <Button variant="outline" onClick={() => setEditing(true)}>
            Change goal
          </Button>
          {feedback}
        </section>
      ) : (
      <TaskCard n={1} id="part-goal" title="Choose this cycle’s business goal" status="now">
        {(
          <div className="flex flex-wrap items-center gap-4">
            <label className="flex w-full flex-col gap-1 sm:w-auto">
              <span className="sr-only">Business goal</span>
              <select
                autoFocus={editing}
                value={chosen}
                onChange={(e) => setMetric(e.target.value)}
                className="min-h-12 w-full border-2 border-brand px-4 font-semibold sm:w-auto sm:min-w-[280px]"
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
        {feedback}
      </TaskCard>
      )}

      <TaskCard n={2} id="part-items" title="Read the three items to talk about" status={itemsState}>
        {results?.hidden && <Empty title={results.hidden_message ?? ""} />}
        {results && !results.hidden && cards.length === 0 && (
          <Empty title="The three items appear after you set the goal." />
        )}
        {cards.length > 0 && (
          <>
            {results?.cards_notice && (
              <div role="status" className="t-small mb-4 flex flex-wrap items-center gap-3 rounded-lg bg-fall-bg px-4 py-3 text-ink">
                <span className="min-w-[14rem] flex-1">{results.cards_notice} The explanations below are the standard text.</span>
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
