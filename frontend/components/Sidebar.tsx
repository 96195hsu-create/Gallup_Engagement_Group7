"use client";

import Link from "next/link";
import { Brand } from "./Brand";
import { DateField } from "./DateField";
import { ManageCycle } from "./ManageCycle";
import { CycleSelect } from "./CycleSwitcher";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { FLOW, currentScreen, isOpen as stepOpen, type Screen } from "@/lib/flow";
import { useTeam } from "@/lib/team";
import { CheckIcon, ChevronIcon } from "./ui";

// Two-level stepper: 4 phases, 7 steps (ui_reference J). Steps 3 and 4 (SPEC 15.2) are optional. A step that is not
// open yet (lib/flow.ts) shows a lock and opens as a preview; its tooltip says what to finish first.
type Step = { n: Screen; name: string; href: string; optional?: boolean };
const PHASES: { n: number; name: string; hint: string; steps: Step[] }[] = [
  { n: 1, name: "Learn", hint: "Survey results", steps: [{ n: 1, name: "Read the results", href: "/results" }] },
  {
    n: 2,
    name: "Meet",
    hint: "With the team",
    steps: [
      { n: 2, name: "Plan the meeting", href: "/kit" },
      { n: 3, name: "Invite the team", href: "/invite", optional: true },
      { n: 4, name: "Gather input", href: "/input", optional: true },
    ],
  },
  { n: 3, name: "Commit", hint: "Agree on actions", steps: [{ n: 5, name: "Record what was agreed", href: "/meeting" }] },
  {
    n: 4,
    name: "Fulfill",
    hint: "Follow through",
    steps: [
      { n: 6, name: "Track actions", href: "/track" },
      { n: 7, name: "Review and decide", href: "/review" },
    ],
  },
];
const TOP = [
  { href: "/", name: "Home" },
  { href: "/overview", name: "Survey overview" },
];
const RECORDS = [
  { href: "/scores", name: "Score record" },
  { href: "/history", name: "Decision history" },
  { href: "/summary", name: "Cycle summary" },
  { href: "/metrics", name: "Is the app working?" },
  { href: "/about", name: "About this app" },
];

function TopLink({ href, active, children }: { href: string; active: boolean; children: React.ReactNode }) {
  const { confirmLeave } = useTeam();
  return (
    <Link
      href={href}
      onClick={(e) => !confirmLeave() && e.preventDefault()}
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

function StepDot({ n, state }: { n: number; state: "done" | "current" | "later" | "locked" | "optional" }) {
  const style = {
    done: "bg-brand text-white",
    current: "border-2 border-brand bg-surface text-action",
    later: "border border-muted/60 bg-surface text-muted",
    locked: "border border-dashed border-muted/70 bg-surface text-muted",
    optional: "border border-dashed border-action bg-surface text-action",
  }[state];
  return (
    <span className={`z-[1] flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[0.75rem] font-semibold ${style}`} aria-hidden>
      {state === "done" ? <CheckIcon size={11} /> : n}
    </span>
  );
}

export function Sidebar() {
  const path = usePathname();
  const { state, refresh, confirmLeave } = useTeam();
  const stage = state?.cycle.stage ?? 0;
  const current = currentScreen(stage);
  const editing = state?.cycle.reopened_from != null;
  const reviewed = stage === 6; // every step is done; what is left is to finish the cycle or keep going
  const phaseOf = (pathName: string) => PHASES.find((p) => p.steps.some((s) => s.href === pathName))?.n;
  const currentPhase = PHASES.find((p) => p.steps.some((s) => s.n === current))!.n;
  const [open, setOpen] = useState<Record<number, boolean>>({});
  const isOpen = (n: number) => open[n] ?? (n === currentPhase || n === phaseOf(path));
  const allOpen = PHASES.every((p) => isOpen(p.n));

  const stale = (n: Screen) => state?.stale.some((s) => s.screen === n);
  const optionalDone = (n: Screen) => (n === 3 ? Boolean(state?.cycle.invite_sent_on) : Boolean(state?.cycle.form_opened_on));
  const stepState = (s: Step) =>
    !stepOpen(s.n, stage)
      ? "locked"
      : s.optional
        ? optionalDone(s.n) || stage >= 4
          ? "done"
          : "optional"
        : s.n < current || reviewed
          ? "done"
          : s.n === current
            ? "current"
            : "later";
  const phaseState = (p: (typeof PHASES)[number]) => {
    const built = p.steps.filter((s) => !s.optional);
    if (reviewed || built.every((s) => s.n < current)) return "done";
    return p.n === currentPhase ? "current" : "later";
  };

  return (
    <aside className="sticky top-0 hidden h-screen w-[240px] shrink-0 flex-col overflow-y-auto border-r border-line bg-surface px-3.5 py-6 md:flex">
      <Link href="/" className="px-3 pb-5" aria-label="EnvolAI home" onClick={(e) => !confirmLeave() && e.preventDefault()}>
        <Brand />
      </Link>
      {TOP.map((l) => (
        <TopLink key={l.href} href={l.href} active={path === l.href}>
          {l.name}
        </TopLink>
      ))}

      <div className="mt-6 flex items-center px-3 pb-2">
        <p className="t-small text-muted">This cycle</p>
        <button
          type="button"
          onClick={() => setOpen(Object.fromEntries(PHASES.map((p) => [p.n, !allOpen])))}
          aria-expanded={allOpen}
          className="press t-caption ml-auto min-h-8 cursor-pointer rounded-md border border-line px-3 text-ink hover:bg-soft"
        >
          {allOpen ? "Close all" : "Open all"}
        </button>
      </div>

      <CycleSelect />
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
              <summary className="flex min-h-11 items-center gap-3 rounded-lg px-3 py-2 hover:bg-soft">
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
                      {st === "optional" && <span className="t-caption rounded-full bg-chip px-2 py-0.5 font-semibold text-muted">Optional</span>}
                      {st === "locked" && (
                        <svg aria-hidden width="12" height="12" viewBox="0 0 12 12" className="text-muted">
                          <rect x="2" y="5.5" width="8" height="5.5" rx="1" fill="none" stroke="currentColor" strokeWidth="1.3" />
                          <path d="M4 5.5V4a2 2 0 0 1 4 0v1.5" fill="none" stroke="currentColor" strokeWidth="1.3" />
                        </svg>
                      )}
                      {stale(s.n) && <span title="Something earlier changed" className="h-2 w-2 rounded-full bg-fall-bar" />}
                      {s.n === current && editing ? (
                        <span className="t-caption rounded-full bg-tint px-2 py-0.5 font-semibold text-action">Editing</span>
                      ) : (
                        st === "current" && !here && <span className="t-caption rounded-full bg-tint px-2 py-0.5 font-semibold text-action">Now</span>
                      )}
                    </>
                  );
                  return (
                    <li key={s.n}>
                      <Link
                        href={s.href}
                        title={st === "locked" ? `Preview. ${FLOW[s.n].locked}` : undefined}
                        onClick={(e) => !confirmLeave() && e.preventDefault()}
                        aria-current={here ? "page" : undefined}
                        className={`relative flex items-center gap-2.5 rounded-lg px-1.5 py-1.5 ${here ? "bg-tint font-semibold" : st === "current" ? "font-semibold hover:bg-soft" : st === "locked" ? "text-muted hover:bg-soft" : "hover:bg-soft"}`}
                      >
                        {body}
                      </Link>
                    </li>
                  );
                })}
              </ol>
            </details>
          );
        })}
      </nav>
      <div className="px-3 pt-3">
        <ManageCycle />
      </div>

      <p className="t-small mt-6 px-3 pb-2 text-muted">Records</p>
      {RECORDS.map((r) => (
        <TopLink key={r.href} href={r.href} active={path === r.href}>
          {r.name}
        </TopLink>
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
  const links = [...TOP, ...PHASES.flatMap((p) => p.steps.map((s) => ({ href: s.href, name: `${s.n} ${s.name}` }))), ...RECORDS];
  return (
    <nav className="flex items-center gap-1 overflow-x-auto border-b border-line bg-surface px-2 py-2 md:hidden" aria-label="Screens">
      <Link href="/" className="shrink-0 px-2" aria-label="EnvolAI home">
        <Brand />
      </Link>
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
