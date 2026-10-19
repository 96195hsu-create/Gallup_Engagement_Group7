"use client";

import { useState } from "react";
import { ActionBar, Button, ButtonLink, Card, ChangeChip, ChevronIcon, DraftLabel, Empty, Note, Page, PageHeader, QPill, TaskCard, TextLink } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api, type CardRow, type ItemRow, type Results } from "@/lib/api";
import { LEVEL_NAME, LEVEL_ORDER, splitPercentile } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const roleName = (c: CardRow) => (c.role === "strength" ? "Strength" : "Opportunity");

function RolePill({ card }: { card: CardRow }) {
  return (
    <span
      className={`t-small inline-flex shrink-0 rounded-full px-2.5 py-0.5 font-semibold ${
        card.decline ? "bg-flag-bar text-white" : card.role === "strength" ? "bg-brand text-white" : "bg-chip text-ink"
      }`}
    >
      {roleName(card)}
    </span>
  );
}

/** One picked item. The strength gets a green frame, the flagged opportunity a red one; the rest a grey top edge. */
function PickCard({ card }: { card: CardRow }) {
  const [pct, band] = splitPercentile(card.percentile_text);
  const strength = card.role === "strength";
  const frame = card.decline ? "border-2 border-flag-bar bg-flag-row" : strength ? "border-2 border-brand bg-rise-bg/40" : "border border-line bg-surface";
  return (
    <article className={`flex flex-col overflow-hidden rounded-[10px] ${frame}`}>
      <span className={`h-1.5 ${card.decline ? "bg-flag-bar" : strength ? "bg-brand" : "bg-[#a3a5a3]"}`} aria-hidden />
      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-center gap-2">
          <RolePill card={card} />
          <span className="ml-auto font-bold">{card.item_id}</span>
        </div>
        <p className="voice mb-5 mt-3 text-[1.25rem] leading-snug">{card.text}</p>
        <div className="mt-auto flex items-end gap-3 border-t border-line pt-3">
          <span className="t-figure">{card.mean}</span>
          <span className="t-small leading-tight">
            <ChangeChip change={card.change} decline={card.decline} />
            <span className="mt-0.5 block">
              {pct} <span className="font-semibold">{band}</span>
            </span>
          </span>
        </div>
      </div>
    </article>
  );
}

/** Code-built wording for why each item was picked (ranking order: strength, lowest, second lowest). */
function headline(i: number) {
  return ["The best of the 12.", "The lowest of the 12.", "The second lowest."][i] ?? "";
}
function tieLine(c: CardRow) {
  if (!c.tied_with.length) return "No tie.";
  const rule = c.decided_by === "foundational" ? "Q01 to Q06 win ties" : "the lower item number wins ties";
  return `Tied with ${c.tied_with.join(" and ")}. ${c.item_id} wins because ${rule}.`;
}

const STEPS = ["Rank all 12 by score", "Rank them by percentile", "Average the two ranks", "Best = strength, two lowest = opportunities"];

function WhyThese({ cards }: { cards: CardRow[] }) {
  const flagged = cards.filter((c) => c.decline).map((c) => c.item_id);
  return (
    <details open className="mt-5 border-t border-line pt-4">
      <summary className="flex items-center gap-2 font-semibold text-action">
        <ChevronIcon />
        Why these three?
      </summary>
      <p className="t-caption mt-2 flex flex-wrap items-center gap-x-1.5 text-muted">
        <span className="font-semibold">How they are picked:</span>
        {STEPS.map((s, i) => (
          <span key={s}>
            {i + 1}. {s}
            {i < STEPS.length - 1 && <span aria-hidden> →</span>}
          </span>
        ))}
      </p>
      <ul>
        {cards.map((c, i) => (
          <li key={c.item_id} className="grid gap-2 border-b border-line py-3 md:grid-cols-[130px_1fr_1.4fr]">
            <span>
              <RolePill card={c} />
            </span>
            <span>
              <span className="font-bold">{c.item_id}</span> {c.label}
            </span>
            <span>
              <span className="block font-semibold">{headline(i)}</span>
              <span className="t-small block text-muted">{tieLine(c)}</span>
              {c.manager_driven && <span className="t-small block text-muted">This one depends a lot on you as manager.</span>}
              {c.why_source === "model" && <span className="t-small mt-1 block">{c.why}</span>}
            </span>
          </li>
        ))}
      </ul>
      <Note>
        The business goal{flagged.length ? ` and the drop${flagged.length > 1 ? "s" : ""} in ${flagged.join(" and ")}` : ""} never change the picks.{" "}
        {cards[0]?.why_source === "model" && <DraftLabel />}
      </Note>
    </details>
  );
}

/** "Overall …" card that expands in place into all 12 items, grouped by level (ui_reference R). */
function AllItems({ items, overall, cards }: { items: ItemRow[]; overall: NonNullable<Results["overall"]>; cards: CardRow[] }) {
  const [open, setOpen] = useState(false);
  const role = (id: string) => cards.find((c) => c.item_id === id);
  const row = (it: ItemRow) => (
    <li key={it.item_id} className="grid grid-cols-[52px_1fr_auto_auto_44px] items-center gap-2 border-t border-line py-1.5">
      <QPill id={it.item_id} decline={it.decline} size="sm" />
      <span className="leading-tight">
        {it.label}
        {role(it.item_id) && <span className="t-caption block text-muted">{roleName(role(it.item_id)!)}</span>}
      </span>
      <span className="font-semibold">{it.mean}</span>
      <ChangeChip change={it.change} decline={it.decline} />
      <span className="t-small text-right text-muted">{splitPercentile(it.percentile_text)[0]}</span>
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
        <ChangeChip change={overall.change} />
        <span className="text-muted">{splitPercentile(overall.percentile_text)[0]} percentile</span>
        <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="ml-auto flex cursor-pointer items-center gap-1.5 font-semibold text-action">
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
        Change since the previous survey. Percentiles are a Synthetic Benchmark. Trends and charts are in the <TextLink href="/scores">Score record</TextLink>.
      </Note>
    </Card>
  );
}

/** Step 1 of 7 (SPEC steps 0 and 1): set the goal, read the three picks. */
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
  const cards = step >= 1 ? results?.cards ?? [] : [];
  const goalSet = Boolean(state?.goal);

  return (
    <Page
      bar={
        <ActionBar next="Pick the topics and get an agenda and questions">
          <ButtonLink href="/kit" variant="primary" icon="arrow">
            Plan the meeting
          </ButtonLink>
        </ActionBar>
      }
    >
      <PageHeader step={1} title="Read your results">
        Two things to do here, then move on.
      </PageHeader>

      {state?.new_survey_notice && (
        <p className="t-small rounded-lg bg-fall-bg px-4 py-3 text-fall" role="status">
          {state.new_survey_notice}
        </p>
      )}

      <TaskCard n={1} title="Choose this cycle’s business goal" status={goalSet && !editing ? "done" : "now"}>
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
            <label className="flex flex-col gap-1">
              <span className="sr-only">Business goal</span>
              <select
                autoFocus={editing}
                value={metric || state?.goal?.metric_id || ""}
                onChange={(e) => setMetric(e.target.value)}
                className="min-h-12 min-w-[280px] border-2 border-brand px-4 text-[1.0625rem] font-semibold"
              >
                <option value="">Choose a metric…</option>
                {state?.metrics.map((m) => (
                  <option key={m.metric_id} value={m.metric_id}>
                    {m.label}
                  </option>
                ))}
              </select>
            </label>
            {!goalSet && (
              <Button variant="outline" busy={pending === "set_goal"} busyLabel="Setting goal…" onClick={() => run("set_goal", { metric_id: metric || null })}>
                Set goal
              </Button>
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
        <Note>The goal gives context. It doesn’t change which items are picked.</Note>
        {feedback}
      </TaskCard>

      <TaskCard n={2} title="Read the three items to talk about" status={goalSet ? "now" : "todo"}>
        {results?.hidden && <Empty title={results.hidden_message ?? ""} />}
        {results && !results.hidden && cards.length === 0 && (
          <Empty title="The three items appear after you set the goal.">One strength and two opportunities, picked by code from this team’s results.</Empty>
        )}
        {cards.length > 0 && (
          <>
            <div className="grid gap-4 md:grid-cols-3">
              {cards.map((c) => (
                <PickCard key={c.item_id} card={c} />
              ))}
            </div>
            <WhyThese cards={cards} />
          </>
        )}
      </TaskCard>

      {results?.overall && results.items && <AllItems items={results.items} overall={results.overall} cards={cards} />}
    </Page>
  );
}
