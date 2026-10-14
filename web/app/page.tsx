"use client";

import Link from "next/link";
import { BandPill, Change, Empty, Figure, Note, Panel, linkButton } from "@/components/ui";
import { api, type Scores } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const NEXT_STEP = [
  { text: "New results are in. Set this cycle's goal, then read them.", href: "/results", cta: "Open results" },
  { text: "Results are ready. Prepare the team conversation.", href: "/kit", cta: "Prepare the conversation" },
  { text: "Your conversation kit is ready. After the meeting, record what the team decided.", href: "/meeting", cta: "Record the meeting" },
  { text: "Record the team's reasons and commitments.", href: "/meeting", cta: "Record the meeting" },
  { text: "Check in with the team on how the commitments are going.", href: "/review", cta: "Start the review" },
  { text: "Choose the next step with your team.", href: "/review", cta: "Choose next step" },
];

/** Overall mean by survey year, plotted from the formatted values (display only). */
function TrendChart({ years }: { years: Scores["years"] }) {
  const shown = years.filter((y) => !y.hidden && y.overall);
  if (shown.length < 2) return null;
  const vals = shown.map((y) => Number(y.overall));
  const lo = Math.floor((Math.min(...vals) - 0.15) * 10) / 10;
  const hi = Math.ceil((Math.max(...vals) + 0.15) * 10) / 10;
  const W = 420, H = 140, PX = 28, PY = 22;
  const x = (i: number) => PX + (i * (W - 2 * PX)) / (years.length - 1);
  const y = (v: number) => PY + ((hi - v) * (H - 2 * PY)) / (hi - lo);
  const pts = years.map((yr, i) => (!yr.hidden && yr.overall ? [x(i), y(Number(yr.overall))] : null));
  const path = pts.filter(Boolean).map((p, i) => `${i ? "L" : "M"}${p![0]},${p![1]}`).join(" ");
  return (
    <svg viewBox={`0 0 ${W} ${H + 34}`} className="mt-4 w-full" role="img" aria-label="Overall mean by survey year">
      <path d={path} fill="none" stroke="var(--action)" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
      {years.map((yr, i) => {
        const p = pts[i];
        return (
          <g key={yr.survey_id}>
            {p && (
              <>
                <circle cx={p[0]} cy={p[1]} r="4" fill="var(--surface)" stroke="var(--action)" strokeWidth="2" />
                <text x={p[0]} y={p[1] - 10} textAnchor="middle" className="fill-ink text-[12px] font-semibold">
                  {yr.overall}
                </text>
              </>
            )}
            <text x={x(i)} y={H + 12} textAnchor="middle" className="fill-ink text-[12px]">
              {yr.survey_id.replace("-Annual", "")}
            </text>
            <text x={x(i)} y={H + 27} textAnchor="middle" className="fill-[var(--muted)] text-[11px]">
              {yr.hidden ? "Hidden" : `${yr.n} answered`}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export default function Overview() {
  const { state } = useTeam();
  const results = useData(api.results);
  const scores = useData(api.scores);
  const step = state?.cycle.step ?? 0;
  const next = NEXT_STEP[step];
  const goalKpi = scores?.kpis.find((k) => k.metric_id === state?.goal?.metric_id) ?? scores?.kpis[0];
  const maxKpi = goalKpi ? Math.max(...goalKpi.values.map((v) => Number(v.raw))) : 1;

  return (
    <div className="mx-auto max-w-[1040px] space-y-6">
      <section className="flex items-center gap-8 rounded-[20px] border border-line bg-surface px-8 py-7">
        <div>
          <p className="t-small text-muted">Cycle {state?.cycle.cycle_number ?? 1}</p>
          <h1 className="t-display mt-1 max-w-[560px]">{next.text}</h1>
        </div>
        <Link href={next.href} className={`${linkButton} ml-auto shrink-0`}>
          {next.cta}
        </Link>
      </section>

      {results?.hidden ? (
        <Empty title="Results are hidden">{results.hidden_message}</Empty>
      ) : (
        <div className="grid grid-cols-[1.15fr_1fr] gap-6">
          <Panel title="Overall engagement" aside={results?.overall && <BandPill text={results.overall.percentile_text} band={results.overall.band} />}>
            {results?.overall && (
              <div className="flex gap-10">
                <Figure label={`Mean of Q01 to Q12, ${results.survey_id.replace("-Annual", "")}`} value={results.overall.mean} />
                <Figure label="Since the last survey" value={<Change value={results.overall.change} />} />
              </div>
            )}
            {scores && <TrendChart years={scores.years} />}
          </Panel>

          <Panel title="Need levels">
            <table className="t-small w-full">
              <thead className="t-caption text-left text-muted">
                <tr>
                  <th className="pb-2 font-normal">Level</th>
                  <th className="pb-2 pr-5 text-right font-normal">Score</th>
                  <th className="pb-2 pr-5 text-right font-normal">Change</th>
                  <th className="pb-2 text-right font-normal">Lowest item</th>
                </tr>
              </thead>
              <tbody>
                {results?.levels?.map((l) => (
                  <tr key={l.level} className="border-t border-line">
                    <td className="py-2.5">
                      <span className="font-medium">{l.name}</span>
                      <span className="t-caption block text-muted">{l.question}</span>
                    </td>
                    <td className="py-2.5 pr-5 text-right font-semibold">{l.mean}</td>
                    <td className="py-2.5 pr-5 text-right">
                      <Change value={l.change} />
                    </td>
                    <td className="py-2.5 text-right text-muted">{l.lowest_item}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Note>{results?.levels_note}</Note>
          </Panel>

          <Panel title="Who answered">
            <div className="flex gap-10">
              <Figure label="People who answered" value={results?.n} />
              <Figure label="Invited" value={results?.eligible} />
              <Figure label="Response rate" value={results?.response_rate} />
            </div>
          </Panel>

          <Panel title={goalKpi ? `${goalKpi.label} by year` : "Goal by year"}>
            <div className="space-y-2.5">
              {goalKpi?.values.map((v) => (
                <div key={v.period_id} className="t-small flex items-center gap-3">
                  <span className="w-10 text-muted">{v.period_id.replace("-Annual", "")}</span>
                  <span className="h-2 flex-1 overflow-hidden rounded-full bg-fill">
                    <span className="block h-full rounded-full bg-black/25" style={{ width: `${(Number(v.raw) / maxKpi) * 100}%` }} />
                  </span>
                  <span className="w-14 text-right font-semibold">{v.value}</span>
                </div>
              ))}
            </div>
            <Note>{scores?.evidence_note}</Note>
          </Panel>
        </div>
      )}

      {results?.cards && results.cards.length > 0 && (
        <Panel title="Picked for this cycle" aside={<Link href="/results" className="t-small font-medium text-action hover:underline">See why</Link>}>
          <div className="flex gap-2">
            {results.cards.map((c) => (
              <span key={c.item_id} className="t-small rounded-full bg-fill px-3.5 py-1.5">
                <span className="font-medium">{c.item_id}</span> {c.label}
              </span>
            ))}
          </div>
        </Panel>
      )}

      <p className="t-caption pt-2 text-center text-muted">
        This page covers one team only. There are no comparisons with other teams and no splits by people.
      </p>
    </div>
  );
}
