"use client";

import { BandPill, ButtonLink, Empty, Note } from "@/components/ui";
import { api, type Scores } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const NEXT = [
  { title: "Read the results and set this cycle’s goal", href: "/results", cta: "Start step 1" },
  { title: "Prepare the team conversation", href: "/kit", cta: "Start step 2" },
  { title: "Prepare the team conversation", href: "/kit", cta: "Start step 2" },
  { title: "Record what the team decided", href: "/meeting", cta: "Start step 3" },
  { title: "Check in with the team", href: "/review", cta: "Start step 4" },
  { title: "Choose the next step with your team", href: "/review", cta: "Open review" },
];

/** Overall mean by survey year, from the formatted values (display only). Numbers sit beside each point. */
function TrendChart({ years }: { years: Scores["years"] }) {
  const shown = years.filter((y) => !y.hidden && y.overall);
  if (shown.length < 2) return <p className="t-small text-muted">Not enough surveys above the privacy threshold to draw a trend.</p>;
  const vals = shown.map((y) => Number(y.overall));
  const lo = Math.floor((Math.min(...vals) - 0.1) * 10) / 10;
  const hi = Math.ceil((Math.max(...vals) + 0.1) * 10) / 10;
  const W = 920, H = 170, PX = 48, PY = 28; // viewBox ~ rendered width, so text stays at its real size
  const x = (i: number) => PX + (i * (W - 2 * PX)) / Math.max(1, years.length - 1);
  const y = (v: number) => PY + ((hi - v) * (H - 2 * PY)) / (hi - lo || 1);
  const pts = years.map((yr, i) => (!yr.hidden && yr.overall ? ([x(i), y(Number(yr.overall))] as const) : null));
  const path = pts.filter(Boolean).map((p, i) => `${i ? "L" : "M"}${p![0]},${p![1]}`).join(" ");
  return (
    <svg viewBox={`0 0 ${W} ${H + 36}`} className="w-full" role="img" aria-label="Engagement, mean of Q01 to Q12, by survey year">
      <path d={path} fill="none" stroke="var(--brand)" strokeWidth="2" />
      {years.map((yr, i) => {
        const p = pts[i];
        return (
          <g key={yr.survey_id}>
            {p && (
              <>
                <circle cx={p[0]} cy={p[1]} r="4" fill="var(--surface)" stroke="var(--brand)" strokeWidth="2" />
                <text x={p[0]} y={p[1] - 11} textAnchor="middle" className="fill-[var(--ink)] text-[13px] font-semibold">{yr.overall}</text>
              </>
            )}
            <text x={x(i)} y={H + 14} textAnchor="middle" className="fill-[var(--ink)] text-[12px]">{yr.survey_id.replace("-Annual", "")}</text>
            <text x={x(i)} y={H + 29} textAnchor="middle" className="fill-[var(--muted)] text-[11px]">{yr.hidden ? "Results hidden" : `${yr.n} responded`}</text>
          </g>
        );
      })}
    </svg>
  );
}

function Stat({ label, value, children }: { label: string; value: React.ReactNode; children?: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-line bg-surface p-5">
      <p className="t-small text-muted">{label}</p>
      <p className="t-figure mt-2">{value}</p>
      {children && <div className="t-small mt-2 flex flex-wrap items-center gap-2 text-muted">{children}</div>}
    </div>
  );
}

/** Dashboard: your next step, three numbers, one chart (ui_reference rule 7). Read-only; no model call. */
export default function Dashboard() {
  const { state } = useTeam();
  const results = useData(api.results);
  const scores = useData(api.scores);
  const next = NEXT[state?.cycle.step ?? 0];
  const kpi = scores?.kpis.find((k) => k.metric_id === state?.goal?.metric_id);
  const latest = kpi?.values[kpi.values.length - 1];
  const before = kpi?.values[kpi.values.length - 2];

  return (
    <div className="mx-auto max-w-[980px] space-y-6 pb-12">
      <section className="flex flex-wrap items-center gap-6 rounded-xl bg-ink px-8 py-7 text-white">
        <div>
          <p className="t-step text-[#7fd1a5]">Your next step</p>
          <h1 className="t-title mt-1">{next.title}</h1>
        </div>
        <ButtonLink href={next.href} primary>
          {next.cta}
        </ButtonLink>
      </section>

      {results?.hidden ? (
        <Empty title={results.hidden_message ?? ""} />
      ) : (
        <div className="grid gap-4 md:grid-cols-3">
          <Stat label="Engagement, Q01 to Q12" value={results?.overall?.mean ?? "…"}>
            {results?.overall && (
              <>
                <span>{results.overall.change} since the last survey</span>
                <BandPill text={results.overall.percentile_text} band={results.overall.band} />
              </>
            )}
          </Stat>
          <Stat label="People who responded" value={results ? `${results.n} of ${results.eligible}` : "…"}>
            {results?.response_rate && <span>{results.response_rate}, enough to show results</span>}
          </Stat>
          <Stat label={kpi ? kpi.label : "Business goal"} value={latest ? latest.value : "Not set"}>
            {kpi && before ? (
              <span>
                {before.value} in {before.period_id.replace("-Annual", "")}, {kpi.better} is better
              </span>
            ) : (
              <span>Set it on Read results.</span>
            )}
          </Stat>
        </div>
      )}

      <section className="rounded-xl border border-line bg-surface p-6">
        <h2 className="t-panel mb-2">Engagement over three surveys</h2>
        {scores && <TrendChart years={scores.years} />}
        <Note>
          One team only. No comparisons with other teams and no splits by people. Percentiles are a Synthetic Benchmark.
        </Note>
      </section>
    </div>
  );
}
