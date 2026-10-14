"use client";

import Link from "next/link";
import { useTeam } from "@/lib/team";

const STEP_NAMES = ["Set goal", "Understand results", "Prepare", "Capture decisions", "Review", "Recalibrate"];

export function TopBar() {
  const { teams, teamId, setTeamId, state, error } = useTeam();
  const step = state?.cycle.step ?? 0;

  return (
    <header className="material-light edge-fade sticky top-0 z-20">
      <div className="flex items-center gap-4 px-10 pb-3 pt-5">
        <div className="min-w-0">
          <select
            value={teamId}
            onChange={(e) => setTeamId(e.target.value)}
            className="t-title -ml-1.5 max-w-[340px] cursor-pointer rounded-lg border-transparent bg-transparent py-0.5 pl-1.5 pr-7 hover:bg-fill"
            aria-label="Team"
          >
            {teams.map((t) => (
              <option key={t.team_id} value={t.team_id}>
                {t.team_name}
              </option>
            ))}
          </select>
          <span className="t-caption text-muted">Demo mode: all teams</span>
          {state && (
            <p className="t-small text-muted">
              {state.team.department_name}. {state.survey.n} of {state.survey.eligible} people answered the {state.survey.survey_id.replace("-Annual", "")} survey.
            </p>
          )}
        </div>
        <Link href="/history" className="press t-small ml-auto rounded-full px-3 py-1.5 font-medium text-action hover:bg-action-soft">
          Decision history
        </Link>
        <span className="t-caption rounded-full bg-mid-bg px-2.5 py-1 font-medium text-mid">Synthetic demo data</span>
      </div>

      <nav className="px-10 pb-3" aria-label="Where you are in this cycle">
        <ol className="inline-flex rounded-[10px] bg-fill p-[3px]">
          {STEP_NAMES.map((name, i) => (
            <li
              key={name}
              aria-current={i === step ? "step" : undefined}
              className={`t-caption rounded-[8px] px-3 py-1 ${
                i === step ? "bg-white font-semibold text-ink shadow-[0_1px_2px_rgba(0,0,0,0.1),0_2px_8px_rgba(0,0,0,0.06)]" : i < step ? "text-ink/75" : "text-muted"
              }`}
            >
              {i < step && <span className="mr-1 text-high" aria-label="done">✓</span>}
              {name}
            </li>
          ))}
        </ol>
      </nav>
      {error && <div className="t-small bg-low-bg px-10 py-2 text-low">{error}</div>}
    </header>
  );
}
