"use client";

import { useEffect, useState } from "react";
import { AiPanels } from "@/components/AiMonitor";
import { InfoTip, Tag } from "@/components/ui";
import { formatDate } from "@/components/DateField";
import { api, type ProductKpis, type Rate } from "@/lib/api";

/** SPEC 15.3 Metrics page: the product success measures (SPEC 4 item 14), computed by the back end across teams. No
 *  team is named. Only the demo presenter account sees them. Laid out as the path a team takes (meet → commit →
 *  fulfill), one ring each, so the page reads by shape and colour rather than by sentences (user 2026-11-25). */
export default function MetricsPage() {
  const [kpis, setKpis] = useState<ProductKpis | null>(null);
  const [blocked, setBlocked] = useState(false);
  useEffect(() => {
    api.metrics().then(setKpis).catch(() => setBlocked(true));
  }, []);

  return (
    <div className="mx-auto w-full max-w-[960px] space-y-6 pb-12">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="t-title">Is the app working?</h1>
        {kpis && (
          <>
            <Tag>{kpis.label}</Tag>
            <span className="t-small rounded-full border border-line bg-surface px-3 py-1 font-semibold" title="Across all teams · no team is named">
              {formatDate(kpis.window.from)} – {formatDate(kpis.window.to)}
            </span>
          </>
        )}
      </div>
      {blocked && <p className="text-muted">Only the demo presenter account sees measures across teams. Sign in as the demo presenter.</p>}
      {kpis && (
        <div className="grid gap-3 md:grid-cols-3">
          <Measure phase={2} title="Teams that talked" rate={kpis.conversation_rate} unit="teams"
            about={`Teams with enough survey answers that held their team conversation within ${kpis.conversation_days} days of the survey.`} />
          <Measure phase={3} title="Shared ownership" rate={kpis.shared_ownership_rate} unit="plans"
            about="Plans with at least one commitment owned by someone other than the manager." />
          <Measure phase={4} title="Reviews held" rate={kpis.review_completion_rate} unit="reviews"
            about="Reviews that were due and have been recorded. Reviews not yet due are left out." />
        </div>
      )}
      {kpis && <AiPanels />}
    </div>
  );
}

const PHASE_NAME: Record<number, string> = { 2: "Meet", 3: "Commit", 4: "Fulfill" };

/** One tile: the phase it belongs to, the share large and coloured, a thin bar, the count. */
function Measure({ phase, title, rate, unit, about }: { phase: number; title: string; rate: Rate; unit: string; about: string }) {
  const none = !rate.denominator;
  const width = none ? 0 : (rate.numerator / rate.denominator) * 100;
  return (
    <div className={`rounded-lg p-5 ${none ? "border border-dashed border-line bg-soft" : "border border-line bg-surface"}`}>
      <div className="flex items-center justify-between">
        {/* numbered as the phases in the sidebar, so the tiles read as the team's path */}
        <p className="t-caption flex items-center gap-1.5 font-semibold">
          <span className="flex h-4 w-4 items-center justify-center rounded bg-ink text-[10px] text-white">{phase}</span>
          {PHASE_NAME[phase]}
        </p>
        <InfoTip text={about} />
      </div>
      <p className={`mt-2 text-[2.5rem] font-bold leading-none ${rate.numerator ? "text-rise" : "text-muted"}`}>{rate.rate ?? "–"}</p>
      <p className="mt-2 font-semibold">{title}</p>
      <div className={`mt-3 h-1.5 rounded-full ${none ? "border border-dashed border-line" : "bg-chip"}`}>
        {width > 0 && <div className="h-1.5 rounded-full bg-brand" style={{ width: `${width}%` }} />}
      </div>
      <p className="t-small mt-1.5 text-muted">
        {none ? "Nothing to count yet" : `${rate.numerator} of ${rate.denominator} ${rate.denominator === 1 ? unit.slice(0, -1) : unit}`}
      </p>
    </div>
  );
}
