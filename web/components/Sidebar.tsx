"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";

// Screens of one cycle, in order (SPEC 5.1). A real sequence, so it is numbered.
const CYCLE = [
  { href: "/results", n: 1, name: "Results", sub: "Set the goal, read results", steps: [0, 1] },
  { href: "/kit", n: 2, name: "Conversation kit", sub: "Questions for the team", steps: [2] },
  { href: "/meeting", n: 3, name: "After the meeting", sub: "Reasons and commitments", steps: [3] },
  { href: "/review", n: 4, name: "Review", sub: "Check in, decide what's next", steps: [4, 5] },
];

export function Sidebar() {
  const path = usePathname();
  const { state, refresh } = useTeam();
  const step = state?.cycle.step ?? 0;

  const row = (href: string, children: React.ReactNode) => (
    <Link
      href={href}
      aria-current={path === href ? "page" : undefined}
      className={`press block rounded-[10px] px-3 py-2 ${path === href ? "bg-black/[0.08] font-medium" : "hover:bg-black/[0.04]"}`}
    >
      {children}
    </Link>
  );

  return (
    <aside className="material-heavy flex w-[240px] shrink-0 flex-col border-r border-line px-3 pb-5 pt-7">
      <div className="px-3 pb-8">
        <div className="t-headline">State of the Team</div>
        <div className="t-caption text-muted">From survey results to team action</div>
      </div>

      {row("/", <span className="t-small">Team overview</span>)}

      <div className="t-caption mt-7 px-3 pb-2 font-semibold text-muted">This cycle</div>
      <div className="space-y-0.5">
        {CYCLE.map((s) => {
          const done = step > Math.max(...s.steps);
          const current = s.steps.includes(step);
          return (
            <div key={s.href}>
              {row(
                s.href,
                <span className="flex items-start gap-2.5">
                  <span
                    aria-label={done ? "done" : current ? "current step" : "upcoming"}
                    className={`t-caption mt-[1px] flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full font-semibold ${
                      done ? "bg-high text-white" : current ? "bg-action text-white" : "border border-black/20 text-muted"
                    }`}
                  >
                    {done ? "✓" : s.n}
                  </span>
                  <span>
                    <span className="t-small block">{s.name}</span>
                    <span className="t-caption block text-muted">{s.sub}</span>
                  </span>
                </span>,
              )}
            </div>
          );
        })}
      </div>

      <div className="t-caption mt-7 px-3 pb-2 font-semibold text-muted">Records</div>
      {row("/scores", <span className="t-small">Score record</span>)}
      {row("/history", <span className="t-small">Decision history</span>)}

      <div className="mt-auto px-3">
        {state && (
          <label className="t-caption mb-4 block text-muted">
            Demo date
            {/* SPEC 2.3: in demo mode the presenter can move the date forward only */}
            <input
              type="date"
              value={state.demo_today}
              min={state.demo_today}
              onChange={async (e) => {
                if (!e.target.value || e.target.value < state.demo_today) return;
                await api.setDemoToday(e.target.value).catch(() => undefined);
                await refresh();
              }}
              className="t-small mt-1 block w-full bg-white/70 px-2.5 py-1.5 text-ink"
            />
          </label>
        )}
        <p className="t-caption text-muted">Synthetic demo data. No real people, teams or Gallup client data.</p>
      </div>
    </aside>
  );
}
