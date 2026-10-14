"use client";

import Link from "next/link";
import { useState } from "react";
import { BandPill, Button, Change, DeclineBadge, Empty, Note, PageTitle, Panel, linkButton } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api, type CardRow, type ItemRow } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const LEVEL_ORDER = [
  ["basic", "Basic needs"],
  ["individual", "Individual contribution"],
  ["teamwork", "Teamwork"],
  ["growth", "Growth"],
] as const;

// Strength green, opportunity 1 red, opportunity 2 ochre (ui_reference)
const CARD_EDGE = ["bg-high", "bg-low-accent", "bg-mid"];

/** Previous (hollow) and current (filled) mean on a 3.5–5 scale. Display only. */
function DotLine({ mean, prev }: { mean: string; prev: string | null }) {
  const pos = (v: string) => `${Math.min(100, Math.max(0, ((Number(v) - 3.5) / 1.5) * 100))}%`;
  if (mean === "Insufficient data") return null;
  return (
    <div className="relative h-4 w-28" aria-hidden>
      <div className="absolute top-[7px] h-px w-full bg-black/10" />
      {prev && <span className="absolute top-[3px] h-2.5 w-2.5 -translate-x-1/2 rounded-full border-[1.5px] border-faint bg-surface" style={{ left: pos(prev) }} />}
      <span className="absolute top-[3px] h-2.5 w-2.5 -translate-x-1/2 rounded-full bg-ink" style={{ left: pos(mean) }} />
    </div>
  );
}

function PickCard({ card, i }: { card: CardRow; i: number }) {
  return (
    <article className="relative flex flex-col overflow-hidden rounded-[20px] border border-line bg-surface p-6">
      <span className={`absolute inset-x-0 top-0 h-[3px] ${CARD_EDGE[i]}`} aria-hidden />
      <div className="mb-4 flex items-start gap-2">
        <div>
          <div className="t-small font-semibold">{card.role === "strength" ? "Strength" : `Opportunity ${i}`}</div>
          <div className="t-caption text-muted">
            {card.item_id} {card.label}
          </div>
        </div>
        {card.decline && (
          <span className="ml-auto">
            <DeclineBadge />
          </span>
        )}
      </div>

      <p className="voice mb-6 text-[1.375rem] leading-[1.3]">{card.text}</p>

      <div className="mt-auto border-t border-line pt-4">
        <dl className="flex gap-8">
          <div>
            <dt className="t-caption text-muted">Mean</dt>
            <dd className="t-figure mt-1">{card.mean}</dd>
          </div>
          <div>
            <dt className="t-caption text-muted">Change</dt>
            <dd className="t-figure mt-1">
              <Change value={card.change} decline={card.decline} />
            </dd>
          </div>
        </dl>
        <div className="t-caption mt-3 flex items-center gap-2 text-muted">
          Percentile <BandPill text={card.percentile_text} band={card.band} />
        </div>
      </div>

      <p className="t-small mt-5 text-muted">{card.why}</p>
      {card.goal_context && <p className="t-small mt-2 text-muted">{card.goal_context}</p>}
      {card.tied_with.length > 0 && (
        <p className="t-caption mt-2 text-muted">
          Tied with {card.tied_with.join(", ")} on combined rank {card.combined}; picked by{" "}
          {card.decided_by === "foundational" ? "the rule that prefers Q01 to Q06" : "the lower item number"}.
        </p>
      )}
    </article>
  );
}

function ItemTable({ items }: { items: ItemRow[] }) {
  const [filter, setFilter] = useState<string>("all");
  const groups = LEVEL_ORDER.filter(([k]) => filter === "all" || filter === k);
  const row = (it: ItemRow) => (
    <tr key={it.item_id} className="border-t border-line align-top">
      <td className="t-caption py-3 pr-4 pt-[0.95rem] font-semibold text-muted">{it.item_id}</td>
      <td className="voice py-3 pr-6 text-[0.9375rem] leading-snug">{it.text}</td>
      <td className="py-3 pr-5 text-right font-semibold">{it.mean}</td>
      <td className="py-3 pr-5 text-right text-muted">{it.prev_mean ?? "—"}</td>
      <td className="py-3 pr-5 text-right">
        <Change value={it.change} decline={it.decline} className={it.decline ? "font-semibold" : ""} />
      </td>
      <td className="py-3 pr-5 pt-[0.85rem]">
        <DotLine mean={it.mean} prev={it.prev_mean} />
      </td>
      <td className="py-3 pr-4 pt-[0.7rem]">
        <BandPill text={it.percentile_text} band={it.band} />
      </td>
      <td className="py-3 pr-4 text-right text-muted">{it.n}</td>
      <td className="py-3 pt-[0.7rem] text-right">{it.decline && <DeclineBadge />}</td>
    </tr>
  );
  return (
    <Panel
      title="All twelve items, by need level"
      aside={
        <select value={filter} onChange={(e) => setFilter(e.target.value)} className="t-small px-3 py-1.5" aria-label="Show need level">
          <option value="all">All levels</option>
          {LEVEL_ORDER.map(([k, n]) => (
            <option key={k} value={k}>
              {n}
            </option>
          ))}
        </select>
      }
    >
      <table className="t-small w-full">
        <thead className="t-caption text-left text-muted">
          <tr>
            <th className="pb-2 font-normal">Item</th>
            <th className="pb-2 font-normal">Statement</th>
            <th className="pb-2 pr-5 text-right font-normal">Mean</th>
            <th className="pb-2 pr-5 text-right font-normal">Previous</th>
            <th className="pb-2 pr-5 text-right font-normal">Change</th>
            <th className="pb-2 pr-5 font-normal">Previous and now</th>
            <th className="pb-2 font-normal">Percentile</th>
            <th className="pb-2 pr-4 text-right font-normal">Answers</th>
            <th className="pb-2" />
          </tr>
        </thead>
        {groups.map(([k, name]) => (
          <tbody key={k}>
            <tr>
              <td colSpan={9} className="t-small pb-1 pt-6 font-semibold">
                {name}
              </td>
            </tr>
            {items.filter((i) => i.level === k).map(row)}
          </tbody>
        ))}
        {filter === "all" && (
          <tbody>
            <tr>
              <td colSpan={9} className="t-small pb-1 pt-6 font-semibold">
                Overall satisfaction <span className="font-normal text-muted">(not part of the Q12 levels)</span>
              </td>
            </tr>
            {items.filter((i) => i.item_id === "Q00").map(row)}
          </tbody>
        )}
      </table>
    </Panel>
  );
}

export default function ResultsPage() {
  const { state, m } = useTeam();
  const results = useData(api.results);
  const { run, feedback, pending } = useAction();
  const [metric, setMetric] = useState("");
  const step = state?.cycle.step ?? 0;

  return (
    <div className="mx-auto max-w-[1080px] space-y-8">
      <Panel>
        <div className="flex flex-wrap items-center gap-3">
          <div className="mr-auto">
            <h2 className="t-headline">Business goal</h2>
            <p className="t-small mt-0.5 text-muted">
              {state?.goal
                ? `${state.goal.label}, starting at ${state.goal.baseline ?? "no value yet"} in ${state.goal.baseline_period?.replace("-Annual", "")}.`
                : "Choose the result your team is responsible for. It frames the conversation and never changes the ranking."}
            </p>
          </div>
          <select value={metric} onChange={(e) => setMetric(e.target.value)} className="t-small px-3 py-2" aria-label="Business goal">
            <option value="">Choose a metric</option>
            {state?.metrics.map((m) => (
              <option key={m.metric_id} value={m.metric_id}>
                {m.label}
              </option>
            ))}
          </select>
          <Button busy={pending === "set_goal"} primary={!state?.goal} onClick={() => run("set_goal", { metric_id: metric || null })}>
            Set goal
          </Button>
          {state?.goal && <Button busy={pending === "change_goal"} onClick={() => run("change_goal", { metric_id: metric || null })}>Change goal</Button>}
        </div>
        {feedback}
      </Panel>

      {state?.new_survey_notice && <div className="t-small rounded-xl bg-mid-bg px-4 py-3 text-mid">{state.new_survey_notice}</div>}

      {!results ? null : results.hidden ? (
        <Empty title="Results are hidden">{results.hidden_message}</Empty>
      ) : (
        <>
          {step >= 1 && results.cards && results.cards.length > 0 && (
            <section>
              <PageTitle
                title="What to talk about with your team"
                subtitle={
                  <>
                    Overall mean {results.overall?.mean}, <Change value={results.overall?.change ?? null} /> since the last survey.
                  </>
                }
                aside={<BandPill text={results.overall?.percentile_text ?? ""} band={results.overall?.band ?? null} />}
              />
              <div className="grid grid-cols-3 gap-5">
                {results.cards.map((c, i) => (
                  <PickCard key={c.item_id} card={c} i={i} />
                ))}
                {Array.from({ length: Math.max(0, 3 - results.cards.length) }, (_, i) => (
                  <article key={`empty-${i}`} className="flex items-center justify-center rounded-[20px] border border-dashed border-black/10 p-6 text-muted">
                    {m("INSUFFICIENT_DATA")}
                  </article>
                ))}
              </div>
            </section>
          )}
          {results.items && <ItemTable items={results.items} />}
          <Note>{results.synthetic_benchmark_note}</Note>
          {step >= 1 && (
            <div className="flex justify-end">
              <Link href="/kit" className={linkButton}>
                Prepare the conversation
              </Link>
            </div>
          )}
        </>
      )}
    </div>
  );
}
