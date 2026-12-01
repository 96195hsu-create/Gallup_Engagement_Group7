"use client";

import Link from "next/link";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { usePresenter } from "@/lib/presenter";
import { api } from "@/lib/api";
import { year } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { DateField } from "./DateField";

/** Team picker (only the manager's own teams), one line of context for the page, the signed-in account, and the
 *  assistant on the right. */
export function TopBar({ onAsk }: { onAsk: () => void }) {
  const { teams, teamId, setTeamId, state, error, confirmLeave, refresh } = useTeam();
  const [menu, setMenu] = useState(false); // the account menu: demo date and sign out (moved out of the sidebar)
  const path = usePathname();
  const router = useRouter();
  const [account, setAccount] = useState<string | null>(null);
  const presenter = usePresenter();

  useEffect(() => {
    api
      .me()
      .then((r) => setAccount(r.account?.name ?? null))
      .catch(() => undefined);
  }, []);

  // the demo presenter sees on every page that the AI needs a look (OPEN_ITEMS #110); read once a minute
  const [alert, setAlert] = useState(false);
  useEffect(() => {
    if (!presenter) return;
    const read = () => !document.hidden && api.monitor(1).then((m) => setAlert(m.health.alerts.length > 0), () => undefined);
    read();
    const t = setInterval(read, 60_000);
    return () => clearInterval(t);
  }, [presenter]);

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
        "/": survey,
        "/overview": `${survey} · ${state.survey.n} responses`,
        "/results": `${survey}, ${state.survey.n} of ${state.survey.eligible} responded`,
        "/track": `Today ${state.demo_today}`,
        "/scores": `Every survey for this team`,
      }[path] ?? goal;
  }

  return (
    <header className="no-print border-b border-line bg-surface">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 md:px-6 2xl:px-10">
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
          <span
            className="relative ml-auto"
            onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setMenu(false)}
            onKeyDown={(e) => e.key === "Escape" && setMenu(false)}
          >
            <button
              type="button"
              aria-haspopup="menu"
              aria-expanded={menu}
              onClick={() => setMenu(!menu)}
              className="t-small inline-flex min-h-10 cursor-pointer items-center gap-1.5 rounded-lg px-3 text-muted hover:bg-soft hover:text-ink"
            >
              {account}
              {alert && presenter && <span role="img" aria-label="The AI needs a look" title="The AI needs a look" className="h-2 w-2 rounded-full bg-flag-bar" />}
              <svg width="10" height="10" viewBox="0 0 12 12" aria-hidden className={menu ? "rotate-180" : ""}>
                <path d="M2 4l4 4 4-4" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>
            {menu && (
              <div className="absolute right-0 top-11 z-30 w-64 rounded-lg border border-line bg-surface p-4 shadow-lg">
                {state && (
                  <div className="t-small text-muted">
                    <p className="mb-1">Demo date</p>
                    {/* SPEC 2.3: in demo mode the presenter can move the date forward only */}
                    <DateField
                      label="Demo date"
                      value={state.demo_today}
                      min={state.demo_today}
                      onChange={async (d) => {
                        if (d < state.demo_today) return;
                        await api.setDemoToday(d).catch(() => undefined);
                        await refresh();
                      }}
                      className="t-small w-full text-ink"
                    />
                    <p className="t-caption mt-2">Synthetic demo data</p>
                  </div>
                )}
                {/* the across-team measures (SPEC 15.3) are for the demo presenter only: kept here, out of the sidebar (user 2026-11-29) */}
                {presenter && (
                  <Link href="/metrics" onClick={() => setMenu(false)} className="mt-3 block rounded-lg border border-line px-3 py-2 font-semibold text-action hover:bg-tint">
                    Is the app working?
                    {alert && <span className="ml-2 rounded-full bg-flag-bg px-2 py-0.5 text-flag">! AI</span>}
                  </Link>
                )}
                <button type="button" onClick={signOut} className="mt-3 w-full cursor-pointer rounded-lg border border-line px-3 py-2 text-left font-semibold text-action hover:bg-tint">
                  Sign out
                </button>
              </div>
            )}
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
      {error && <div className="t-small bg-flag-bg px-4 py-2 text-flag md:px-6 2xl:px-10" role="status">{error}</div>}
    </header>
  );
}
