"use client";

import { Fragment, useState } from "react";
import { BandPill, Change, Note, PageTitle, Panel } from "@/components/ui";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const LEVEL_NAMES: Record<string, string> = {
  basic: "Basic needs",
  individual: "Individual contribution",
  teamwork: "Teamwork",
  growth: "Growth",
};

/** Score record: every survey year for this team. Years below the privacy threshold stay hidden. */
export default function ScoresPage() {
  const { state } = useTeam();
  const scores = useData(api.scores);
  const [mode, setMode] = useState<"means" | "percentiles">("means");
  if (!scores) return null;
  const years = scores.years;
  const latest = years[years.length - 1];
  const yearLabel = (id: string) => id.replace("-Annual", "");

  const cell = (y: (typeof years)[number], item: string) => {
    if (y.hidden) return <span className="text-faint">Hidden</span>;
    const v = y.items[item];
    if (!v) return "—";
    return mode === "means" ? <span className="font-medium">{v.mean}</span> : <BandPill text={v.percentile_text} band={v.band} />;
  };

  const itemRow = (id: string, label: React.ReactNode) => (
    <tr key={id} className="border-t border-line">
      <td className="py-2.5 pr-4">
        <span className="t-caption mr-2 font-semibold text-muted">{id}</span>
        {label}
      </td>
      {years.map((y) => (
        <td key={y.survey_id} className="py-2.5 pr-6 text-right">
          {cell(y, id)}
        </td>
      ))}
      <td className="py-2.5 text-right">
        {latest && !latest.hidden ? <Change value={latest.items[id]?.change ?? null} decline={latest.items[id]?.decline} /> : "—"}
      </td>
    </tr>
  );

  return (
    <div className="mx-auto max-w-[1040px] space-y-6">
      <PageTitle
        title="Score record"
        subtitle="Every survey for this team."
        aside={
          <div className="t-small inline-flex rounded-[10px] bg-fill p-[3px]" role="tablist" aria-label="Show">
            {(["means", "percentiles"] as const).map((m) => (
              <button
                key={m}
                role="tab"
                aria-selected={mode === m}
                onClick={() => setMode(m)}
                className={`press rounded-[8px] px-3.5 py-1 ${mode === m ? "bg-white font-semibold shadow-[0_1px_2px_rgba(0,0,0,0.1),0_2px_8px_rgba(0,0,0,0.06)]" : "text-muted"}`}
              >
                {m === "means" ? "Means" : "Percentiles"}
              </button>
            ))}
          </div>
        }
      />

      <Panel>
        <table className="t-small w-full">
          <thead className="t-caption text-left text-muted">
            <tr>
              <th className="pb-2 font-normal">Item</th>
              {years.map((y) => (
                <th key={y.survey_id} className="pb-2 pr-6 text-right font-normal">
                  <span className="t-small block font-semibold text-ink">{yearLabel(y.survey_id)}</span>
                  {y.n} answered
                </th>
              ))}
              <th className="pb-2 text-right font-normal">
                <span className="t-small block font-semibold text-ink">Change</span>
                since {years.length > 1 ? yearLabel(years[years.length - 2].survey_id) : "—"}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr className="border-t border-line">
              <td className="py-2.5 font-semibold">Overall, Q01 to Q12</td>
              {years.map((y) => (
                <td key={y.survey_id} className="py-2.5 pr-6 text-right font-semibold">
                  {y.hidden ? (
                    <span className="font-normal text-faint">Hidden</span>
                  ) : mode === "means" ? (
                    y.overall
                  ) : (
                    <BandPill text={y.overall_percentile_text ?? ""} band={y.overall_band} />
                  )}
                </td>
              ))}
              <td className="py-2.5 text-right font-semibold">
                <Change value={latest?.overall_change ?? null} />
              </td>
            </tr>
            {Object.keys(LEVEL_NAMES).map((lvl) => (
              <Fragment key={lvl}>
                <tr>
                  <td colSpan={years.length + 2} className="t-small pb-1 pt-6 font-semibold">
                    {LEVEL_NAMES[lvl]}
                  </td>
                </tr>
                {scores.items.filter((i) => i.level === lvl).map((i) => itemRow(i.item_id, i.label))}
              </Fragment>
            ))}
            <tr>
              <td colSpan={years.length + 2} className="t-small pb-1 pt-6 font-semibold">
                Overall satisfaction <span className="font-normal text-muted">(not part of the Q12 levels)</span>
              </td>
            </tr>
            {itemRow("Q00", "Overall satisfaction")}
          </tbody>
        </table>
        <Note>
          Percentiles are a Synthetic Benchmark, not Gallup&apos;s official percentiles. Colour bands are project-defined. A year with fewer than five
          answers stays hidden.
        </Note>
      </Panel>

      <Panel title="Business results by year">
        <table className="t-small w-full">
          <thead className="t-caption text-left text-muted">
            <tr>
              <th className="pb-2 font-normal">Metric</th>
              {(scores.kpis[0]?.values ?? []).map((v) => (
                <th key={v.period_id} className="pb-2 pr-6 text-right font-normal">
                  {yearLabel(v.period_id)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {scores.kpis.map((k) => (
              <tr key={k.metric_id} className="border-t border-line">
                <td className="py-2.5">
                  {k.label}
                  {state?.goal?.metric_id === k.metric_id && <span className="t-caption ml-2 rounded-full bg-action-soft px-2 py-0.5 font-medium text-action">Goal</span>}
                </td>
                {k.values.map((v) => (
                  <td key={v.period_id} className="py-2.5 pr-6 text-right font-medium">
                    {v.value}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        <Note>{scores.evidence_note}</Note>
      </Panel>
    </div>
  );
}
