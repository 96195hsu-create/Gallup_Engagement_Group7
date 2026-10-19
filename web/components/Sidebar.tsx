"use client";

import Link from "next/link";
import { DateField } from "./DateField";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { CheckIcon, ChevronIcon } from "./ui";

// Two-level stepper: 4 phases, 7 steps (ui_reference J). Steps 3 and 4 are Demo 1 concepts: visible, never links (O.2).
type Step = { n: number; name: string; href?: string };
const PHASES: { n: number; name: string; hint: string; steps: Step[] }[] = [
  { n: 1, name: "Learn", hint: "Survey results", steps: [{ n: 1, name: "Read the results", href: "/results" }] },
  {
    n: 2,
    name: "Meet",
    hint: "With the team",
    steps: [{ n: 2, name: "Plan the meeting", href: "/kit" }, { n: 3, name: "Invite the team" }, { n: 4, name: "Gather input" }],
  },
  { n: 3, name: "Commit", hint: "Agree on actions", steps: [{ n: 5, name: "Record what was agreed", href: "/meeting" }] },
  {
    n: 4,
    name: "Fulfill",
    hint: "Follow through",
    steps: [{ n: 6, name: "Track actions", href: "/track" }, { n: 7, name: "Review and decide", href: "/review" }],
  },
];
const TOP = [
  { href: "/", name: "Dashboard" },
  { href: "/overview", name: "Survey overview" },
];
const RECORDS = [
  { href: "/scores", name: "Score record" },
  { href: "/history", name: "Decision history" },
];

/** SPEC cycles.step (0–5) → the display step it waits on. Display labels only; SPEC steps are unchanged. */
export function displayStep(specStep: number): number {
  return [1, 1, 2, 5, 6, 7][specStep] ?? 1;
}

function TopLink({ href, active, children }: { href: string; active: boolean; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={`block rounded-lg px-3 py-2 text-[1.0625rem] ${active ? "bg-tint font-semibold text-action" : "text-ink hover:bg-soft"}`}
    >
      {children}
    </Link>
  );
}

function PhaseTile({ n, state }: { n: number; state: "done" | "current" | "later" }) {
  const style = { done: "bg-brand text-white", current: "bg-ink text-white", later: "bg-chip text-muted" }[state];
  return (
    <span className={`flex h-[26px] w-[26px] shrink-0 items-center justify-center rounded-md text-[0.8125rem] font-semibold ${style}`} aria-hidden>
      {state === "done" ? <CheckIcon size={14} /> : n}
    </span>
  );
}

function StepDot({ n, state }: { n: number; state: "done" | "current" | "later" | "soon" }) {
  const style = {
    done: "bg-brand text-white",
    current: "border-2 border-brand bg-surface text-action",
    later: "border border-muted/60 bg-surface text-muted",
    soon: "border border-dashed border-muted/70 bg-surface text-muted",
  }[state];
  return (
    <span className={`z-[1] flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[0.75rem] font-semibold ${style}`} aria-hidden>
      {state === "done" ? <CheckIcon size={11} /> : n}
    </span>
  );
}

export function Sidebar() {
  const path = usePathname();
  const { state, refresh } = useTeam();
  const current = displayStep(state?.cycle.step ?? 0);
  const phaseOf = (pathName: string) => PHASES.find((p) => p.steps.some((s) => s.href === pathName))?.n;
  const currentPhase = PHASES.find((p) => p.steps.some((s) => s.n === current))!.n;
  const [open, setOpen] = useState<Record<number, boolean>>({});
  const isOpen = (n: number) => open[n] ?? (n === currentPhase || n === phaseOf(path));

  const stepState = (s: Step) => (!s.href ? "soon" : s.n < current ? "done" : s.n === current ? "current" : "later");
  const phaseState = (p: (typeof PHASES)[number]) => {
    const built = p.steps.filter((s) => s.href);
    if (built.every((s) => s.n < current)) return "done";
    return p.n === currentPhase ? "current" : "later";
  };

  return (
    <aside className="sticky top-0 hidden h-screen w-[248px] shrink-0 flex-col overflow-y-auto border-r border-line bg-surface px-3.5 py-6 md:flex">
      <Link href="/" className="px-3 pb-6 text-[1.3125rem]">
        State of the <span className="font-bold">Team</span>
      </Link>
      {TOP.map((l) => (
        <TopLink key={l.href} href={l.href} active={path === l.href}>{l.name}</TopLink>
      ))}

      <div className="mt-6 flex items-center px-3 pb-2">
        <p className="t-small text-muted">This cycle</p>
        <button
          type="button"
          onClick={() => setOpen(Object.fromEntries(PHASES.map((p) => [p.n, true])))}
          className="press t-caption ml-auto cursor-pointer rounded-md border border-line px-2 py-1 text-ink hover:bg-soft"
        >
          Open all
        </button>
      </div>

      <nav aria-label="This cycle" className="space-y-1">
        {PHASES.map((p) => {
          const ps = phaseState(p);
          return (
            <details
              key={p.n}
              open={isOpen(p.n)}
              onToggle={(e) => {
                const o = (e.currentTarget as HTMLDetailsElement).open;
                if (o !== isOpen(p.n)) setOpen((s) => ({ ...s, [p.n]: o }));
              }}
            >
              <summary className="flex items-center gap-3 rounded-lg px-3 py-2 hover:bg-soft">
                <PhaseTile n={p.n} state={ps} />
                <span className="min-w-0 flex-1 leading-tight">
                  <span className={`block text-[1.0625rem] font-semibold ${ps === "later" ? "text-muted" : "text-ink"}`}>{p.name}</span>
                  <span className="t-caption block text-muted">{p.hint}</span>
                </span>
                {ps === "later" && !isOpen(p.n) && (
                  <span className="t-caption text-muted">
                    {p.steps.length} step{p.steps.length > 1 ? "s" : ""}
                  </span>
                )}
                <ChevronIcon />
              </summary>
              <ol className="relative mb-1 ml-[22px] mt-0.5 before:absolute before:bottom-3 before:left-[9px] before:top-3 before:w-px before:bg-line">
                {p.steps.map((s) => {
                  const st = stepState(s);
                  const here = s.href === path;
                  const body = (
                    <>
                      <StepDot n={s.n} state={st} />
                      <span className="flex-1">{s.name}</span>
                      {st === "soon" && (
                        <span title="Coming in Demo 1" className="t-caption rounded-full bg-chip px-2 py-0.5 font-semibold text-muted">
                          Soon
                        </span>
                      )}
                      {st === "current" && !here && <span className="t-caption rounded-full bg-tint px-2 py-0.5 font-semibold text-action">Now</span>}
                    </>
                  );
                  return (
                    <li key={s.n}>
                      {s.href ? (
                        <Link
                          href={s.href}
                          aria-current={here ? "page" : undefined}
                          className={`relative flex items-center gap-2.5 rounded-lg px-1.5 py-1.5 ${here ? "bg-tint font-semibold" : st === "current" ? "font-semibold hover:bg-soft" : "hover:bg-soft"}`}
                        >
                          {body}
                        </Link>
                      ) : (
                        <span className="flex items-center gap-2.5 px-1.5 py-1.5 text-muted">{body}</span>
                      )}
                    </li>
                  );
                })}
              </ol>
            </details>
          );
        })}
      </nav>

      <p className="t-small mt-6 px-3 pb-2 text-muted">Records</p>
      {RECORDS.map((r) => (
        <TopLink key={r.href} href={r.href} active={path === r.href}>{r.name}</TopLink>
      ))}

      <div className="mt-auto px-3 pt-6">
        {state && (
          <div className="t-caption mb-4 text-muted">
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
          </div>
        )}
        <p className="t-small text-muted">Synthetic demo data</p>
      </div>
    </aside>
  );
}

/** Below 768 px the sidebar becomes a top bar (ui_reference, responsive rule). */
export function MobileNav() {
  const path = usePathname();
  const links = [
    ...TOP,
    ...PHASES.flatMap((p) => p.steps.filter((s) => s.href).map((s) => ({ href: s.href!, name: `${s.n} ${s.name}` }))),
    ...RECORDS,
  ];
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
