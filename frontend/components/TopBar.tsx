"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { year } from "@/lib/format";
import { useTeam } from "@/lib/team";

/** Team picker (only the manager's own teams), one line of context for the page, the signed-in account, and the
 *  assistant on the right. */
export function TopBar({ onAsk }: { onAsk: () => void }) {
  const { teams, teamId, setTeamId, state, error, confirmLeave } = useTeam();
  const path = usePathname();
  const router = useRouter();
  const [account, setAccount] = useState<string | null>(null);

  useEffect(() => {
    api
      .me()
      .then((r) => setAccount(r.account?.name ?? null))
      .catch(() => undefined);
  }, []);

  const signOut = async () => {
    if (!confirmLeave()) return;
    await api.logout().catch(() => undefined);
    router.push("/login");
  };

  let context = "";
  if (state) {
    const survey = `${year(state.survey.survey_id)} survey`;
    const goal = state.goal ? `Goal: ${state.goal.label.toLowerCase()}` : survey;
    context =
      {
        "/": `${state.cycle.label} · ${survey}`,
        "/overview": `${survey} · ${state.survey.n} responses`,
        "/results": `${survey}, ${state.survey.n} of ${state.survey.eligible} responded`,
        "/track": `Today ${state.demo_today}`,
        "/history": `Now: ${state.cycle.label}`,
        "/scores": `Every survey for this team`,
      }[path] ?? goal;
  }

  return (
    <header className="no-print border-b border-line bg-surface">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 md:px-10">
        {teams.length === 1 ? (
          <span className="px-1 font-semibold">{teams[0].team_name}</span>
        ) : (
          <label className="flex items-center gap-2">
            <span className="sr-only">Team</span>
            <select
              value={teamId}
              onChange={(e) => {
                if (confirmLeave()) setTeamId(e.target.value);
                e.target.blur(); // no lasting focus box after a mouse pick
              }}
              className="team-pick press min-h-10 min-w-[9rem] max-w-[260px] cursor-pointer rounded-lg px-3 font-semibold hover:bg-soft"
            >
              {teams.map((t) => (
                <option key={t.team_id} value={t.team_id}>
                  {t.team_name}
                </option>
              ))}
            </select>
          </label>
        )}
        <span className="text-muted">{context}</span>

        {account && (
          <span className="t-small ml-auto flex items-center gap-2 text-muted">
            {account}
            <button type="button" onClick={signOut} className="min-h-8 cursor-pointer rounded px-2 font-semibold text-action hover:bg-tint hover:underline">
              Sign out
            </button>
          </span>
        )}
        <button
          type="button"
          onClick={onAsk}
          className={`press ${account ? "" : "ml-auto "}inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-lg border border-line px-4 hover:bg-soft`}
        >
          <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden className="text-action">
            <path d="M8 2.5a5.5 5.5 0 1 1-2.6 10.35L2.5 13.5l.75-2.6A5.5 5.5 0 0 1 8 2.5z" stroke="currentColor" strokeWidth="1.4" fill="none" strokeLinejoin="round" />
          </svg>
          Ask
        </button>
      </div>
      {error && <div className="t-small bg-flag-bg px-4 py-2 text-flag md:px-10" role="status">{error}</div>}
    </header>
  );
}
