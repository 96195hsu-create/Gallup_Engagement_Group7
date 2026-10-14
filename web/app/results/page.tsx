"use client";

import { useState } from "react";
import { BandPill, BottomBar, Button, ButtonLink, Change, DeclineBadge, DraftLabel, Empty, Fold, Note, Panel, StepHeader } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api, type CardRow, type ItemRow } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const LEVELS = [
  ["basic", "Basic needs"],
  ["individual", "Individual contribution"],
  ["teamwork", "Teamwork"],
  ["growth", "Growth"],
] as const;
const EDGE = ["bg-brand", "bg-low-mark", "bg-mid"]; // strength green, opportunities red and ochre

/** Previous (hollow) and current (filled) mean on a 3.5–5 scale; the numbers sit beside it. */
function DotLine({ mean, prev }: { mean: string; prev: string | null }) {
  const pos = (v: string) => `${Math.min(100, Math.max(0, ((Number(v) - 3.5) / 1.5) * 100))}%`;
  if (mean === "Insufficient data") return null;
  return (
    <div className="relative h-4 w-24" aria-hidden>
      <div className="absolute top-[7px] h-px w-full bg-line" />
      {prev && <span className="absolute top-[3px] h-2.5 w-2.5 -translate-x-1/2 rounded-full border-[1.5px] border-muted bg-surface" style={{ left: pos(prev) }} />}
      <span className="absolute top-[3px] h-2.5 w-2.5 -translate-x-1/2 rounded-full bg-ink" style={{ left: pos(mean) }} />
    </div>
  );
}

function PickCard({ card, i }: { card: CardRow; i: number }) {
  return (
    <article className="relative flex flex-col overflow-hidden rounded-xl border border-line bg-surface p-5">
      <span className={`absolute inset-x-0 top-0 h-1 ${EDGE[i]}`} aria-hidden />
      <p className="t-small font-semibold">
        {card.role === "strength" ? "Strength" : "Opportunity"} {card.item_id}
      </p>
      <p className="voice mb-5 mt-2 text-[1.2rem] leading-snug">{card.text}</p>
      <div className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-2">
        <span className="t-section font-normal">{card.mean}</span>
        <Change value={card.change} decline={card.decline} />
        {card.decline && <DeclineBadge change={card.change} />}
        <BandPill text={card.percentile_text} band={card.band} />
      </div>
    </article>
  );
}

function ItemTable({ items }: { items: ItemRow[] }) {
  const row = (it: ItemRow) => (
    <tr key={it.item_id} className="border-t border-line align-top">
      <th scope="row" className="t-small py-2.5 pr-3 text-left font-semibold">{it.item_id}</th>
      <td className="voice py-2.5 pr-4">{it.text}</td>
      <td className="py-2.5 pr-4 text-right font-semibold">{it.mean}</td>
      <td className="py-2.5 pr-4 text-right"><Change value={it.change} decline={it.decline} /></td>
      <td className="hidden py-3 pr-4 md:table-cell"><DotLine mean={it.mean} prev={it.prev_mean} /></td>
      <td className="py-2.5 pr-3"><BandPill text={it.percentile_text} band={it.band} /></td>
      <td className="py-2.5 text-right">{it.decline && <DeclineBadge change={it.change} />}</td>
    </tr>
  );
  return (
    <div className="overflow-x-auto">
      <table className="w-full">
        <thead className="t-caption text-left text-muted">
          <tr>
            <th className="pb-2 font-normal">Item</th>
            <th className="pb-2 font-normal">Statement</th>
            <th className="pb-2 pr-4 text-right font-normal">Mean</th>
            <th className="pb-2 pr-4 text-right font-normal">Change</th>
            <th className="hidden pb-2 font-normal md:table-cell">Previous and now</th>
            <th className="pb-2 font-normal">Percentile</th>
            <th className="pb-2" />
          </tr>
        </thead>
        {LEVELS.map(([k, name]) => (
          <tbody key={k}>
            <tr><td colSpan={7} className="t-small pb-1 pt-5 font-semibold">{name}</td></tr>
            {items.filter((i) => i.level === k).map(row)}
          </tbody>
        ))}
        <tbody>
          <tr><td colSpan={7} className="t-small pb-1 pt-5 font-semibold">Overall satisfaction, not part of the Q12 levels</td></tr>
          {items.filter((i) => i.item_id === "Q00").map(row)}
        </tbody>
      </table>
    </div>
  );
}

/** Step 1 of 4 (SPEC steps 0 and 1): set the goal, read the three picks. */
export default function ResultsPage() {
  const { state } = useTeam();
  const results = useData(api.results);
  const { run, feedback, pending } = useAction();
  const [metric, setMetric] = useState("");
  const step = state?.cycle.step ?? 0;
  const cards = step >= 1 ? results?.cards ?? [] : [];

  return (
    <div className="mx-auto max-w-[980px] space-y-6">
      <StepHeader step={1} title="Read your results">
        Pick this cycle’s business goal, then look at the three items to talk about with your team.
      </StepHeader>

      <Panel title="Business goal">
        <div className="flex flex-wrap items-end gap-3">
          <label className="t-small flex flex-col gap-1 text-muted">
            Goal
            <select value={metric || state?.goal?.metric_id || ""} onChange={(e) => setMetric(e.target.value)} className="min-w-[240px] px-3 text-ink">
              <option value="">Choose a metric…</option>
              {state?.metrics.map((m) => (
                <option key={m.metric_id} value={m.metric_id}>{m.label}</option>
              ))}
            </select>
          </label>
          <Button primary={!state?.goal} busy={pending === "set_goal"} busyLabel="Setting goal…" onClick={() => run("set_goal", { metric_id: metric || null })}>
            Set goal
          </Button>
          {state?.goal && (
            <p className="t-small text-muted">
              Starting value <span className="font-semibold text-ink">{state.goal.baseline ?? "—"}</span>
            </p>
          )}
        </div>
        <Note>The goal gives the conversation context. It doesn’t change which items are picked.</Note>
        {feedback}
      </Panel>

      {state?.new_survey_notice && <p className="t-small rounded-lg bg-mid-bg px-4 py-3 text-mid" role="status">{state.new_survey_notice}</p>}

      {results?.hidden && <Empty title={results.hidden_message ?? ""} />}

      {results && !results.hidden && (
        <>
          {cards.length > 0 && (
            <section>
              <h2 className="t-section mb-4">Talk about these three</h2>
              <div className="grid gap-4 md:grid-cols-3">
                {cards.map((c, i) => <PickCard key={c.item_id} card={c} i={i} />)}
              </div>
            </section>
          )}

          {cards.length > 0 && (
            <Fold title="Why these three?" hint={cards[0].why_source === "model" ? "AI draft" : undefined}>
              <ul className="space-y-3">
                {cards.map((c) => (
                  <li key={c.item_id}>
                    {/* the model's sentence starts with the item id; the fallback text does not */}
                    {!c.why.startsWith(c.item_id) && <span className="font-semibold">{c.item_id} </span>}
                    {c.why}
                    {c.tied_with.length > 0 && (
                      <span className="text-muted">
                        {" "}Tied with {c.tied_with.join(", ")};{" "}
                        {c.decided_by === "foundational" ? "Q01 to Q06 come first." : "the lower item number comes first."}
                      </span>
                    )}
                    {c.manager_driven && <span className="text-muted"> It depends on you as manager, so the kit starts with your own reflection.</span>}
                  </li>
                ))}
              </ul>
              {cards[0].why_source === "model" && <p className="mt-3"><DraftLabel /></p>}
            </Fold>
          )}

          <Fold
            title="See all 12 items"
            hint={results.overall ? `Overall ${results.overall.mean}, ${results.overall.change}, ${results.overall.percentile_text}` : undefined}
            open={step === 0}
          >
            {results.items && <ItemTable items={results.items} />}
            <Note>{results.synthetic_benchmark_note}</Note>
          </Fold>
        </>
      )}

      <BottomBar next="Next: get questions and an agenda for the team meeting.">
        <ButtonLink href="/kit" primary>Prepare the conversation</ButtonLink>
      </BottomBar>
    </div>
  );
}
