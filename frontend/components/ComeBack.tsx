"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, type Attention } from "@/lib/api";
import { useTeam } from "@/lib/team";

// Ways back to the cycle (user 2026-11-30, OPEN_ITEMS #106): what waits, the count in the tab's title, and a reminder
// in the manager's own calendar. Nothing is sent by the app.

const TONE: Record<Attention["tone"], string> = {
  late: "bg-flag-bg text-flag",
  today: "bg-brand text-white",
  soon: "bg-fall-bg text-fall",
  idle: "border border-line bg-surface text-ink",
};

/** late and today count as waiting; "soon" and "idle" only show on Home. */
export const waiting = (list: Attention[] | undefined, screen?: number) =>
  (list ?? []).filter((a) => (a.tone === "late" || a.tone === "today") && (screen === undefined || a.screen === screen)).reduce((n, a) => n + a.count, 0);

function ClockIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 16 16" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="8" cy="8" r="6.2" />
      <path d="M8 4.6V8l2.3 1.6" />
    </svg>
  );
}

export function AttentionChips({ list }: { list: Attention[] }) {
  if (!list.length) return null;
  return (
    <ul className="mt-2 flex flex-wrap gap-2">
      {list.map((a) => (
        <li key={a.kind} className={`inline-flex items-center gap-1.5 rounded-full px-3 py-0.5 font-semibold ${TONE[a.tone]}`}>
          <ClockIcon />
          {a.text}
        </li>
      ))}
    </ul>
  );
}

/** The tab reads "(2) EnvolAI" while something is late or due today, so it shows from another tab too. Checked when
 *  the manager comes back to the tab and every 10 minutes; no page is reloaded and no model is called. */
export function TabTitle() {
  const { teamId, state } = useTeam();
  const path = usePathname();
  const [later, setLater] = useState<{ team: string; from: unknown; n: number } | null>(null);
  useEffect(() => {
    if (!teamId) return;
    const check = () =>
      api
        .state(teamId)
        .then((s) => setLater({ team: teamId, from: state, n: waiting(s.attention) }))
        .catch(() => undefined);
    const seen = () => document.visibilityState === "visible" && check();
    const timer = window.setInterval(check, 600_000);
    document.addEventListener("visibilitychange", seen);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", seen);
    };
  }, [teamId, state]);
  // a later check counts only until the app loads a newer state itself
  const n = later && later.team === teamId && later.from === state ? later.n : waiting(state?.attention);
  useEffect(() => {
    const set = () => {
      document.title = n ? `(${n}) EnvolAI` : "EnvolAI";
    };
    set();
    const id = window.setTimeout(set, 300); // after the page's own title
    return () => window.clearTimeout(id);
  }, [n, path]);
  return null;
}

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

/** "Remind me": pick a day and the manager's own calendar brings them back to this step, with a link. */
export function RemindMe() {
  const { teamId, state } = useTeam();
  const [open, setOpen] = useState(false);
  const [saved, setSaved] = useState("");
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const out = (e: MouseEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", out);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("mousedown", out);
      document.removeEventListener("keydown", esc);
    };
  }, [open]);
  if (!state) return null;
  const today = new Date(`${state.demo_today}T00:00:00`);
  const plus = (n: number) => new Date(today.getFullYear(), today.getMonth(), today.getDate() + n);
  const monday = plus(((8 - today.getDay()) % 7) || 7);
  const days = [
    { label: "Tomorrow", date: plus(1) },
    { label: "In 3 days", date: plus(3) },
    { label: "Next Monday", date: monday },
    { label: "In 2 weeks", date: plus(14) },
  ].filter((d, i, all) => all.findIndex((x) => iso(x.date) === iso(d.date)) === i);
  return (
    <div ref={box} className="relative">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => {
          setOpen(!open);
          setSaved("");
        }}
        className="press inline-flex min-h-12 cursor-pointer items-center gap-2 rounded-lg border-2 border-brand bg-surface px-5 text-[1.0625rem] font-bold text-action hover:bg-tint"
      >
        <svg width="18" height="18" viewBox="0 0 20 20" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M10 2.5a5 5 0 0 1 5 5c0 4.2 1.7 5.6 1.7 5.6H3.3S5 11.7 5 7.5a5 5 0 0 1 5-5zM8.3 16.2a1.9 1.9 0 0 0 3.4 0" />
        </svg>
        Remind me
      </button>
      {open && (
        <div className="absolute bottom-full right-0 z-30 mb-2 w-72 rounded-lg border border-line bg-surface p-2 shadow-lg max-sm:left-0 max-sm:right-auto">
          {saved ? (
            <p role="status" className="p-2 font-semibold">
              ✓ {saved}
              <span className="t-small mt-1 block font-normal">Open the downloaded file to put it in your calendar.</span>
            </p>
          ) : (
            <ul>
              {days.map((d) => (
                <li key={d.label}>
                  <a
                    href={`/api/teams/${teamId}/remind.ics?on=${iso(d.date)}`}
                    download
                    onClick={() => window.setTimeout(() => setSaved(`${d.date.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" })}, 9:00`), 0)}
                    className="flex min-h-11 items-center justify-between rounded-md px-3 font-semibold hover:bg-tint"
                  >
                    {d.label}
                    <span className="t-small font-normal text-muted">{d.date.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" })}</span>
                  </a>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
