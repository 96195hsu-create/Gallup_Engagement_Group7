"use client";

import { Fragment, useState } from "react";
import { BandPill, Button, Change, DeclineBadge, Note, Panel, StepHeader } from "@/components/ui";
import { api, type Scores } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const LEVELS: [string, string][] = [
  ["basic", "Basic needs"],
  ["individual", "Individual contribution"],
  ["teamwork", "Teamwork"],
  ["growth", "Growth"],
];
const year = (id: string) => id.replace("-Annual", "");

/** CSV of exactly what the table shows (strings formatted by the backend). */
function downloadCsv(scores: Scores, team: string) {
  const header = ["item", ...scores.years.flatMap((y) => [`${year(y.survey_id)} mean`, `${year(y.survey_id)} percentile`])];
  const rows = scores.items.map((i) => [
    `${i.item_id} ${i.label}`,
    ...scores.years.flatMap((y) => (y.hidden ? ["Results hidden", ""] : [y.items[i.item_id]?.mean ?? "", y.items[i.item_id]?.percentile_text ?? ""])),
  ]);
  const csv = [header, ...rows].map((r) => r.map((c) => `"${c.replace(/"/g, '""')}"`).join(",")).join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([`# Synthetic demo data\n${csv}`], { type: "text/csv" }));
  a.download = `score-record-${team}.csv`;
  a.click();
}

/** Score record: every survey and KPI year for this team, read-only. Years below 5 respondents stay hidden. */
export default function ScoresPage() {
  const { state, teamId } = useTeam();
  const scores = useData(api.scores);
  const results = useData(api.results);
  const [mode, setMode] = useState<"means" | "percentiles">("means");
  if (!scores) return null;
  const years = scores.years;
  const latest = years[years.length - 1];

  const cell = (y: (typeof years)[number], item: string) => {
    if (y.hidden) return <span className="text-muted">Results hidden</span>;
    const v = y.items[item];
    if (!v) return "—";
    return mode === "means" ? v.mean : <BandPill text={v.percentile_text} band={v.band} />;
  };
  const row = (id: string, label: string) => (
    <tr key={id} className="border-t border-line">
      <th scope="row" className="py-2.5 pr-4 text-left font-normal">
        <span className="t-small mr-2 font-semibold">{id}</span>{label}
      </th>
      {years.map((y) => <td key={y.survey_id} className="py-2.5 pr-5 text-right">{cell(y, id)}</td>)}
      <td className="py-2.5 text-right">
        {latest && !latest.hidden && latest.items[id] ? (
          <span className="inline-flex items-center gap-2">
            <Change value={latest.items[id].change} decline={latest.items[id].decline} />
            {latest.items[id].decline && <DeclineBadge change={latest.items[id].change} />}
          </span>
        ) : "—"}
      </td>
    </tr>
  );

  return (
    <div className="mx-auto max-w-[1220px] space-y-6 pb-12">
      <StepHeader title="Score record">Every Q12 survey and business result this team has. Numbers only; the reasons come from team conversations.</StepHeader>

      <Panel
        aside={
          <div className="flex items-center gap-3">
            <div role="group" aria-label="Show" className="inline-flex rounded-lg border border-line p-0.5">
              {(["means", "percentiles"] as const).map((m) => (
                <button key={m} type="button" aria-pressed={mode === m} onClick={() => setMode(m)}
                  className={`t-small min-h-9 cursor-pointer rounded-md px-3 ${mode === m ? "bg-tint font-semibold" : ""}`}>
                  {m === "means" ? "Means" : "Percentiles"}
                </button>
              ))}
            </div>
            <Button onClick={() => downloadCsv(scores, teamId)}>Download CSV</Button>
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="t-caption text-left text-muted">
              <tr>
                <th className="pb-2 font-normal">Item</th>
                {years.map((y) => (
                  <th key={y.survey_id} className="pb-2 pr-5 text-right font-normal">
                    <span className="t-small block font-semibold text-ink">{year(y.survey_id)}</span>n {y.n}
                  </th>
                ))}
                <th className="pb-2 text-right font-normal">
                  <span className="t-small block font-semibold text-ink">Change</span>
                  since {years.length > 1 ? year(years[years.length - 2].survey_id) : "—"}
                </th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-t border-line font-semibold">
                <th scope="row" className="py-2.5 text-left">Overall, Q01 to Q12</th>
                {years.map((y) => (
                  <td key={y.survey_id} className="py-2.5 pr-5 text-right">
                    {y.hidden ? <span className="font-normal text-muted">Results hidden</span>
                      : mode === "means" ? y.overall : <BandPill text={y.overall_percentile_text ?? ""} band={y.overall_band} />}
                  </td>
                ))}
                <td className="py-2.5 text-right"><Change value={latest?.overall_change ?? null} /></td>
              </tr>
              {LEVELS.map(([lvl, name]) => (
                <Fragment key={lvl}>
                  <tr><td colSpan={years.length + 2} className="t-small pb-1 pt-5 font-semibold">{name}</td></tr>
                  {scores.items.filter((i) => i.level === lvl).map((i) => row(i.item_id, i.label))}
                </Fragment>
              ))}
              <tr><td colSpan={years.length + 2} className="t-small pb-1 pt-5 font-semibold">Overall satisfaction, not part of the Q12 levels</td></tr>
              {row("Q00", "Overall satisfaction")}
            </tbody>
          </table>
        </div>
        <Note>
          A survey year with fewer than 5 respondents shows “Results hidden” instead of numbers. Percentiles are a Synthetic Benchmark, not
          Gallup’s official percentiles. High is 75th and above, Middle 50th to 74th, Low below 50th.
        </Note>
      </Panel>

      {results?.levels && (
        <Panel title={`Need levels, ${year(results.survey_id)}`}>
          <table className="w-full">
            <thead className="t-caption text-left text-muted">
              <tr>
                <th className="pb-2 font-normal">Level</th>
                <th className="pb-2 pr-5 text-right font-normal">Score</th>
                <th className="pb-2 pr-5 text-right font-normal">Change</th>
                <th className="pb-2 text-right font-normal">Lowest item</th>
              </tr>
            </thead>
            <tbody>
              {results.levels.map((l) => (
                <tr key={l.level} className="border-t border-line">
                  <th scope="row" className="py-2.5 text-left font-normal">
                    {l.name} <span className="t-small text-muted">{l.question}</span>
                  </th>
                  <td className="py-2.5 pr-5 text-right font-semibold">{l.mean}</td>
                  <td className="py-2.5 pr-5 text-right"><Change value={l.change} /></td>
                  <td className="py-2.5 text-right">{l.lowest_item}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <Note>{results.levels_note}</Note>
        </Panel>
      )}

      <Panel title="Business results, by survey year">
        <table className="w-full">
          <thead className="t-caption text-left text-muted">
            <tr>
              <th className="pb-2 font-normal">Measure</th>
              <th className="pb-2 font-normal">Better when</th>
              {(scores.kpis[0]?.values ?? []).map((v) => <th key={v.period_id} className="pb-2 pr-5 text-right font-normal">{year(v.period_id)}</th>)}
              <th />
            </tr>
          </thead>
          <tbody>
            {scores.kpis.map((k) => (
              <tr key={k.metric_id} className="border-t border-line">
                <th scope="row" className="py-2.5 text-left font-normal">{k.label}</th>
                <td className="py-2.5 text-muted">{k.better}</td>
                {k.values.map((v) => <td key={v.period_id} className="py-2.5 pr-5 text-right">{v.value}</td>)}
                <td className="py-2.5 text-right">
                  {state?.goal?.metric_id === k.metric_id && <span className="t-caption rounded-full bg-tint px-2 py-0.5 font-semibold text-action">Goal</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <Note>Each year covers the 12 months ending at that survey. {scores.evidence_note}</Note>
      </Panel>
    </div>
  );
}
