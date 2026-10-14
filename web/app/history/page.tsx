"use client";

import { useState } from "react";
import { Empty, PageTitle } from "@/components/ui";
import { api } from "@/lib/api";
import { useData } from "@/lib/useData";

const ASSESSMENT: Record<string, string> = {
  positive: "bg-high-bg text-high",
  neutral: "bg-fill text-muted",
  negative: "bg-low-bg text-low",
  mixed: "bg-mid-bg text-mid",
};

/** Decision history: this app's cycles, then the team's earlier decisions as they were written. */
export default function HistoryPage() {
  const history = useData(api.history);
  const [item, setItem] = useState("all");
  if (!history) return null;
  const past = history.past_decisions.filter((d) => item === "all" || d.issue_focus === item);
  const focusItems = [...new Set(history.past_decisions.map((d) => d.issue_focus))].sort();

  return (
    <div className="mx-auto max-w-[860px]">
      <PageTitle
        title="Decision history"
        subtitle="What this team decided, what it did and what it noticed."
        aside={
          <select value={item} onChange={(e) => setItem(e.target.value)} className="t-small px-3 py-1.5" aria-label="Filter by item">
            <option value="all">All items</option>
            {focusItems.map((i) => (
              <option key={i}>{i}</option>
            ))}
          </select>
        }
      />

      {history.cycles.map((c) => (
        <section key={c.cycle_id} className="mb-8 rounded-[20px] border border-line bg-surface p-6">
          <div className="flex items-baseline gap-3">
            <h2 className="t-headline">Cycle {c.cycle_number}</h2>
            <span className="t-small text-muted">{c.status === "active" ? "In progress" : "Closed"}, started {c.started_on}</span>
          </div>
          <p className="t-small mt-2">
            {c.goals.length ? `Goal: ${c.goals.map((g) => g.label + (g.replaced_on ? " (replaced)" : "")).join(", ")}.` : "No goal set yet."}{" "}
            {c.records.length ? `${c.records.length} confirmed records.` : "Nothing confirmed yet."}
          </p>
        </section>
      ))}

      <h2 className="t-headline mb-4">Earlier decisions</h2>
      {past.length === 0 && <Empty title="Nothing for this item">Choose another item to see its decisions.</Empty>}
      <ol className="relative space-y-4 pl-7 before:absolute before:bottom-2 before:left-[7px] before:top-2 before:w-px before:bg-black/10">
        {past.map((d) => (
          <li key={d.decision_id} className="relative">
            <span className="absolute -left-[25px] top-6 h-2.5 w-2.5 rounded-full bg-action ring-4 ring-ground" aria-hidden />
            <article className="rounded-[20px] border border-line bg-surface p-5">
              <div className="t-small mb-2 flex items-center gap-2 text-muted">
                <span>{d.decision_date}</span>
                <span className="font-semibold text-ink">{d.issue_focus}</span>
                <span className={`t-caption ml-auto rounded-full px-2 py-0.5 font-medium ${ASSESSMENT[d.outcome_assessment] ?? "bg-fill text-muted"}`}>
                  {d.outcome_assessment.charAt(0).toUpperCase() + d.outcome_assessment.slice(1)}
                </span>
              </div>
              <p className="voice text-[1.0625rem] leading-snug">{d.summary}</p>
              <p className="t-small mt-3">
                <span className="font-semibold">What they tried. </span>
                {d.intervention}
              </p>
              {d.action && (
                <p className="t-small mt-1 text-muted">
                  Owned by {d.action.owner.toLowerCase()}, {d.action.status.replace("_", " ")}, due {d.action.due_date}.
                </p>
              )}
              {d.followups && d.followups.length > 0 && (
                <ul className="mt-3 space-y-1.5 border-t border-line pt-3">
                  {d.followups.map((f) => (
                    <li key={f.followup_date} className="t-small text-muted">
                      <span className="text-ink">{f.followup_date}</span> {f.qualitative_feedback}
                    </li>
                  ))}
                </ul>
              )}
            </article>
          </li>
        ))}
      </ol>
    </div>
  );
}
