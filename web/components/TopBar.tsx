"use client";

import Link from "next/link";
import { useTeam } from "@/lib/team";

// SPEC 5.1 step names; the page itself says "Step N of 4" for its screen
const STEP_NAMES = ["Set business goal", "Understand results", "Prepare conversation", "Capture decisions", "Review progress", "Recalibrate"];

export function TopBar({ onAsk }: { onAsk: () => void }) {
  const { teams, teamId, setTeamId, state, error } = useTeam();
  const context = state?.goal ? `Goal: ${state.goal.label.toLowerCase()}` : state ? `${state.survey.survey_id.replace("-Annual", "")} survey` : "";

  return (
    <header className="border-b border-line bg-surface">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 md:px-10">
        <label className="flex items-center gap-2">
          <span className="sr-only">Team</span>
          <select value={teamId} onChange={(e) => setTeamId(e.target.value)} className="max-w-[260px] px-3 font-semibold">
            {teams.map((t) => (
              <option key={t.team_id} value={t.team_id}>
                {t.team_name}
              </option>
            ))}
          </select>
        </label>
        <span className="t-small text-muted">
          {context}
          {state && <span className="ml-3">Now: {STEP_NAMES[state.cycle.step].toLowerCase()}</span>}
        </span>
        <span className="t-caption hidden text-muted md:inline">Demo mode: all teams</span>

        <div className="flex items-center gap-3 md:ml-auto">
          <Link href="/history" className="t-small hidden font-semibold text-action hover:underline md:inline">
            Decision history
          </Link>
          <button type="button" onClick={onAsk} className="press inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-lg border border-line px-3 font-semibold hover:bg-page">
            <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden>
              <path d="M2.5 3.5h11v7h-6l-3 2.5v-2.5h-2z" stroke="currentColor" strokeWidth="1.4" fill="none" strokeLinejoin="round" />
            </svg>
            Ask<span className="hidden sm:inline"> the assistant</span>
          </button>
          <span className="t-caption rounded-full bg-mid-bg px-2.5 py-1 font-semibold text-mid">Synthetic demo data</span>
        </div>
      </div>
      {error && <div className="t-small bg-low-bg px-4 py-2 text-low md:px-10" role="status">{error}</div>}
    </header>
  );
}
