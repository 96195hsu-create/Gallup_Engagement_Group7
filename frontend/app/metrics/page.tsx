"use client";

import { useEffect, useState } from "react";
import { Card, Tag } from "@/components/ui";
import { api, type ProductKpis, type Rate } from "@/lib/api";

/** SPEC 15.3 Metrics page: the product success measures (SPEC 4 item 14), computed by the back end across teams. No
 *  team is named. Only the demo presenter account sees them. */
export default function MetricsPage() {
  const [kpis, setKpis] = useState<ProductKpis | null>(null);
  const [blocked, setBlocked] = useState(false);
  useEffect(() => {
    api.metrics().then(setKpis).catch(() => setBlocked(true));
  }, []);

  return (
    <div className="mx-auto w-full max-w-[760px] space-y-5 pb-12">
      <h1 className="t-title flex flex-wrap items-center gap-3">
        Is the app working? {kpis && <Tag>{kpis.label}</Tag>}
      </h1>
      {blocked && <p className="text-muted">Only the demo presenter account sees measures across teams. Sign in as the demo presenter.</p>}
      {kpis && (
        <>
          <p className="text-muted">
            Across all teams, from {kpis.window.from} to {kpis.window.to}. No team is named.
          </p>
          <Measure title="Teams that talked" rate={kpis.conversation_rate} of={`teams with enough survey answers held their team conversation within ${kpis.conversation_days} days of the survey`} />
          <Measure title="Shared ownership" rate={kpis.shared_ownership_rate} of="plans have at least one commitment owned by someone other than the manager" />
          <Measure title="Reviews held" rate={kpis.review_completion_rate} of="reviews that were due have been recorded" />
        </>
      )}
    </div>
  );
}

function Measure({ title, rate, of }: { title: string; rate: Rate; of: string }) {
  return (
    <Card className="flex flex-wrap items-center gap-5 p-6">
      <p className="text-[2.25rem] font-bold leading-none">{rate.rate ?? "–"}</p>
      <div className="min-w-0 flex-1">
        <p className="font-semibold">{title}</p>
        <p className="t-small text-muted">
          {rate.numerator} of {rate.denominator} {of}
        </p>
      </div>
    </Card>
  );
}
