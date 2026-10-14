"use client";

import { useState } from "react";
import { Empty, StepHeader } from "@/components/ui";
import { api } from "@/lib/api";
import { useData } from "@/lib/useData";

const ASSESSMENT: Record<string, string> = {
  positive: "bg-high-bg text-high",
  neutral: "bg-page text-muted",
  negative: "bg-low-bg text-low",
};

/** Decision history: this app's cycles, then the team's earlier decisions as they were written. Read-only in Demo 0. */
export default function HistoryPage() {
  const history = useData(api.history);
  const [item, setItem] = useState("all");
  if (!history) return null;
  const past = history.past_decisions.filter((d) => item === "all" || d.issue_focus === item);
  const items = [...new Set(history.past_decisions.map((d) => d.issue_focus))].sort();

  return (
    <div className="mx-auto max-w-[980px] pb-12">
      <StepHeader title="Decision history">
        What the team chose, what it committed to, what happened, and what it said. Confirmed records are never overwritten.
      </StepHeader>

      {history.cycles.map((c) => (
        <section key={c.cycle_id} className="mb-6 rounded-xl border border-line bg-surface p-6">
          <h2 className="t-panel">Cycle {c.cycle_number}</h2>
          <p className="t-small text-muted">{c.status === "active" ? `In progress, step ${c.step} of 5` : "Closed"}. Started {c.started_on}.</p>
          <p className="mt-2">
            {c.goals.length ? `Business goal: ${c.goals.map((g) => g.label + (g.replaced_on ? " (replaced)" : "")).join(", ")}.` : "No goal set yet."}{" "}
            {c.records.length ? `${c.records.length} confirmed records.` : "Nothing confirmed yet."}
          </p>
        </section>
      ))}

      <div className="mb-4 mt-10 flex flex-wrap items-center gap-3">
        <h2 className="t-section">Earlier decisions</h2>
        <label className="t-small ml-auto flex items-center gap-2 text-muted">
          Item
          <select value={item} onChange={(e) => setItem(e.target.value)} className="px-2 text-ink">
            <option value="all">All items</option>
            {items.map((i) => <option key={i}>{i}</option>)}
          </select>
        </label>
      </div>
      {past.length === 0 && <Empty title="No earlier decisions for this item." />}
      <ol className="relative space-y-4 pl-7 before:absolute before:bottom-2 before:left-[7px] before:top-2 before:w-px before:bg-line">
        {past.map((d) => (
          <li key={d.decision_id} className="relative">
            <span className="absolute -left-[25px] top-6 h-2.5 w-2.5 rounded-full bg-brand ring-4 ring-page" aria-hidden />
            <article className="rounded-xl border border-line bg-surface p-5">
              <div className="t-small mb-2 flex items-center gap-2 text-muted">
                <span>{d.decision_date}</span>
                <span className="font-semibold text-ink">{d.issue_focus}</span>
                <span className={`t-caption ml-auto rounded-full px-2 py-0.5 font-semibold ${ASSESSMENT[d.outcome_assessment] ?? "bg-page text-muted"}`}>
                  {d.outcome_assessment.charAt(0).toUpperCase() + d.outcome_assessment.slice(1)}
                </span>
              </div>
              <p className="voice text-[1.05rem] leading-snug">{d.summary}</p>
              <p className="t-small mt-3"><span className="font-semibold">What they tried. </span>{d.intervention}</p>
              {d.action && (
                <p className="t-small mt-1 text-muted">
                  Owned by {d.action.owner.toLowerCase()}, {d.action.status.replace("_", " ")}, due {d.action.due_date}.
                </p>
              )}
              {d.followups && d.followups.length > 0 && (
                <ul className="mt-3 space-y-1.5 border-t border-line pt-3">
                  {d.followups.map((f) => (
                    <li key={f.followup_date} className="t-small text-muted"><span className="text-ink">{f.followup_date}</span> {f.qualitative_feedback}</li>
                  ))}
                </ul>
              )}
            </article>
          </li>
        ))}
      </ol>
      <p className="t-small mt-6 text-muted">History shows this team only. The assistant can read it to suggest questions, but it never judges whether an action worked.</p>
    </div>
  );
}
