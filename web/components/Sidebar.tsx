"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { CheckIcon } from "./ui";

// Sidebar labels are verbs (ui_reference rule 6). Workflow screens are a real sequence, so they are numbered.
const CYCLE = [
  { href: "/results", n: 1, name: "Read results", steps: [0, 1] },
  { href: "/kit", n: 2, name: "Prepare", steps: [2] },
  { href: "/meeting", n: 3, name: "Record decisions", steps: [3] },
  { href: "/review", n: 4, name: "Review", steps: [4, 5] },
];
const RECORDS = [
  { href: "/scores", name: "Score record" },
  { href: "/history", name: "Decision history" },
];

function NavLink({ href, active, children }: { href: string; active: boolean; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={`relative flex items-center gap-2.5 rounded-lg px-3 py-2 ${active ? "bg-tint font-semibold" : "hover:bg-page"}`}
    >
      {active && <span className="absolute inset-y-1.5 left-0 w-[3px] rounded-full bg-brand" aria-hidden />}
      {children}
    </Link>
  );
}

function StepDot({ n, done, current }: { n: number; done: boolean; current: boolean }) {
  return (
    <span
      aria-label={done ? "done" : current ? "current step" : "upcoming"}
      className={`t-caption flex h-5 w-5 shrink-0 items-center justify-center rounded-full font-semibold ${
        done ? "bg-brand text-white" : current ? "bg-action text-white" : "border border-line text-muted"
      }`}
    >
      {done ? <CheckIcon /> : n}
    </span>
  );
}

export function Sidebar() {
  const path = usePathname();
  const { state, refresh } = useTeam();
  const step = state?.cycle.step ?? 0;

  return (
    <aside className="sticky top-0 hidden h-screen w-[220px] shrink-0 flex-col border-r border-line bg-surface px-3 py-6 md:flex">
      <Link href="/" className="t-panel px-3 pb-6">State of the Team</Link>
      <NavLink href="/" active={path === "/"}>Dashboard</NavLink>

      <p className="t-caption mt-6 px-3 pb-1.5 font-semibold text-muted">This cycle</p>
      {CYCLE.map((s) => (
        <NavLink key={s.href} href={s.href} active={path === s.href}>
          <StepDot n={s.n} done={step > Math.max(...s.steps)} current={s.steps.includes(step)} />
          {s.name}
        </NavLink>
      ))}

      <p className="t-caption mt-6 px-3 pb-1.5 font-semibold text-muted">Records</p>
      {RECORDS.map((r) => (
        <NavLink key={r.href} href={r.href} active={path === r.href}>{r.name}</NavLink>
      ))}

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
              className="t-small mt-1 block w-full px-2 text-ink"
            />
          </label>
        )}
        <p className="t-caption text-muted">Synthetic demo data. No real people, teams or Gallup client data.</p>
      </div>
    </aside>
  );
}

/** Below 768 px the sidebar becomes a top bar (ui_reference, responsive rule). */
export function MobileNav() {
  const path = usePathname();
  const links = [{ href: "/", name: "Dashboard" }, ...CYCLE, ...RECORDS];
  return (
    <nav className="flex gap-1 overflow-x-auto border-b border-line bg-surface px-2 py-2 md:hidden" aria-label="Screens">
      {links.map((l) => (
        <Link
          key={l.href}
          href={l.href}
          aria-current={path === l.href ? "page" : undefined}
          className={`t-small shrink-0 rounded-lg px-3 py-1.5 ${path === l.href ? "bg-tint font-semibold" : ""}`}
        >
          {l.name}
        </Link>
      ))}
    </nav>
  );
}
