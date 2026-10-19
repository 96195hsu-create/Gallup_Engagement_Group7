"use client";

import { useState } from "react";
import { ActionBar, Button, ButtonLink, ChangeChip, DraftLabel, Empty, Note, Page, PageHeader, TaskCard, TextLink } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api, type CardRow } from "@/lib/api";
import { splitPercentile } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

/** One picked item. Grey top edge; the flagged opportunity gets a full red border (rule N). */
function PickCard({ card }: { card: CardRow }) {
  const [pct, band] = splitPercentile(card.percentile_text);
  return (
    <article
      className={`flex flex-col overflow-hidden rounded-[10px] ${card.decline ? "border-2 border-flag-bar bg-flag-row" : "border border-line bg-surface"}`}
    >
      <span className={`h-1.5 ${card.decline ? "bg-flag-bar" : "bg-[#a3a5a3]"}`} aria-hidden />
      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-center gap-2">
          <span className={`t-small rounded-full px-2.5 py-0.5 font-semibold ${card.decline ? "bg-flag-bar text-white" : "bg-chip text-ink"}`}>
            {card.role === "strength" ? "Strength" : "Opportunity"}
          </span>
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

/** Step 1 of 7 (SPEC steps 0 and 1): set the goal, read the three picks. */
export default function ResultsPage() {
  const { state } = useTeam();
  const results = useData(api.results);
  const { run, feedback, pending } = useAction();
  const [metric, setMetric] = useState("");
  const step = state?.cycle.step ?? 0;
  const cards = step >= 1 ? results?.cards ?? [] : [];
  const goalSet = Boolean(state?.goal);

  return (
    <Page
      bar={
        <ActionBar next="Get an agenda and questions for the team meeting">
          <ButtonLink href="/kit" variant="primary" icon="arrow">
            Prepare the conversation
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

      <TaskCard n={1} title="Choose this cycle’s business goal" status={goalSet ? "done" : "now"}>
        <div className="flex flex-wrap items-center gap-4">
          <label className="flex flex-col gap-1">
            <span className="sr-only">Business goal</span>
            <select
              value={metric || state?.goal?.metric_id || ""}
              onChange={(e) => setMetric(e.target.value)}
              className={`min-h-12 min-w-[280px] px-4 text-[1.0625rem] font-semibold ${goalSet ? "" : "border-2 border-brand"}`}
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
          {state?.goal && (
            <p className="text-[1.0625rem]">
              Starting value <span className="font-bold">{state.goal.baseline ?? "—"}</span>
            </p>
          )}
        </div>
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
            <details className="mt-5 border-t border-line pt-4">
              <summary className="font-semibold text-action">
                Why these three? {cards[0].why_source === "model" && <DraftLabel />}
              </summary>
              <ul className="mt-3 space-y-3">
                {cards.map((c) => (
                  <li key={c.item_id}>
                    {/* the model's sentence starts with the item id; the fallback text does not */}
                    {!c.why.startsWith(c.item_id) && <span className="font-semibold">{c.item_id} </span>}
                    {c.why}
                    {c.tied_with.length > 0 && (
                      <span className="text-muted">
                        {" "}
                        Tied with {c.tied_with.join(", ")}; {c.decided_by === "foundational" ? "Q01 to Q06 come first." : "the lower item number comes first."}
                      </span>
                    )}
                    {c.manager_driven && <span className="text-muted"> It depends on you as manager, so the kit starts with your own reflection.</span>}
                  </li>
                ))}
              </ul>
            </details>
          </>
        )}
      </TaskCard>

      {results?.overall && (
        <p className="flex flex-wrap items-center gap-2 text-muted">
          Overall {results.overall.mean} <ChangeChip change={results.overall.change} /> · {splitPercentile(results.overall.percentile_text)[0]} percentile.{" "}
          <TextLink href="/scores">See all 12 items in the Score record</TextLink>
        </p>
      )}
    </Page>
  );
}
