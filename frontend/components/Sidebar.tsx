"use client";

import Link from "next/link";
import { Brand } from "./Brand";
import { waiting } from "./ComeBack";
import { ManageCycle } from "./ManageCycle";
import { CycleSelect } from "./CycleSwitcher";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { SIDEBAR_FOLDED_KEY, readLocal, writeLocal } from "@/lib/local";
import { FLOW, currentScreen, isOpen as stepOpen, type Screen } from "@/lib/flow";
import { useTeam } from "@/lib/team";
import { CheckIcon, ChevronIcon, NowDot } from "./ui";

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

function StepDot({ state }: { state: "done" | "current" | "later" | "locked" | "optional" }) {
  const style = {
    done: "bg-brand text-white",
    current: "border-2 border-brand bg-surface text-action",
    later: "border border-muted/60 bg-surface text-muted",
    locked: "border border-dashed border-muted/70 bg-surface text-muted",
    optional: "border border-dashed border-action bg-surface text-action",
  }[state];
  return (
    <span className={`z-[1] flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[0.75rem] font-semibold ${style}`} aria-hidden>
      {/* numbers only on the four phases (user 2026-11-22): a step shows ✓, a dot when current, or nothing */}
      {state === "done" ? <CheckIcon size={11} /> : state === "current" ? <span className="h-2 w-2 rounded-full bg-action" /> : null}
    </span>
  );
}

export function Sidebar({ compact = false }: { compact?: boolean }) {
  const path = usePathname();
  const { state, confirmLeave } = useTeam();
  const stage = state?.cycle.stage ?? 0;
  const current = currentScreen(stage);
  const editing = state?.cycle.reopened_from != null;
  const reviewed = stage === 6; // every step is done; what is left is to finish the cycle or keep going
  const phaseOf = (pathName: string) => PHASES.find((p) => p.steps.some((s) => s.href === pathName))?.n;
  const currentPhase = PHASES.find((p) => p.steps.some((s) => s.n === current))!.n;
  const [open, setOpen] = useState<Record<number, boolean>>({});
  const isOpen = (n: number) => open[n] ?? (n === currentPhase || n === phaseOf(path));
  const allOpen = PHASES.every((p) => isOpen(p.n));
  // the menu can fold to a thin rail, for small screens or focused work (kept in this browser; user request 2026-11-17)
  const [folded, setFolded] = useState(false);
  useEffect(() => {
    const id = requestAnimationFrame(() => setFolded(readLocal(SIDEBAR_FOLDED_KEY) === "1"));
    return () => cancelAnimationFrame(id);
  }, []);
  const fold = (v: boolean) => {
    setFolded(v);
    writeLocal(SIDEBAR_FOLDED_KEY, v ? "1" : "");
  };
  const foldIcon = (open: boolean) => (
    <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <rect x="2.5" y="3" width="13" height="12" rx="2" />
      <path d="M7 3v12" />
      <path d={open ? "M12 7.5L10.5 9 12 10.5" : "M10.5 7.5L12 9l-1.5 1.5"} />
    </svg>
  );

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

  // while the assistant has folded it, "Show the menu" opens it again until the assistant closes
  const [peek, setPeek] = useState(false);
  useEffect(() => {
    if (compact) return;
    const id = requestAnimationFrame(() => setPeek(false));
    return () => cancelAnimationFrame(id);
  }, [compact]);
  const squeezed = compact && !peek;
  const rail = (extra: string) => (
    <aside className={`sticky top-0 hidden h-screen w-14 shrink-0 flex-col items-center border-r border-line bg-surface py-6 ${extra}`}>
      <button
        type="button"
        onClick={() => (folded ? fold(false) : setPeek(true))}
        aria-label="Show the menu"
        title="Show the menu"
        className="press flex h-10 w-10 cursor-pointer items-center justify-center rounded-lg text-muted hover:bg-soft hover:text-ink"
      >
        {foldIcon(false)}
      </button>
    </aside>
  );
  if (folded) return rail("md:flex");


  return (
    <>
    {squeezed && rail("md:flex 2xl:hidden")}
    <aside className={`sticky top-0 hidden h-screen w-[240px] shrink-0 flex-col overflow-y-auto border-r border-line bg-surface px-3.5 py-6 ${squeezed ? "2xl:flex" : "md:flex"}`}>
      <div className="flex items-start pb-5">
        <Link href="/" className="flex-1 px-3" aria-label="EnvolAI home" onClick={(e) => !confirmLeave() && e.preventDefault()}>
          <Brand />
        </Link>
        <button
          type="button"
          onClick={() => fold(true)}
          aria-label="Hide the menu"
          title="Hide the menu"
          className="press flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-lg text-muted hover:bg-soft hover:text-ink"
        >
          {foldIcon(true)}
        </button>
      </div>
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
                  // steps 3 and 4 branch off "Plan the meeting": a sub-item, no number and no "Optional" chip (user)
                  const branch = s.optional;
                  const body = branch ? (
                    <>
                      <span className="z-[1] flex h-5 w-5 shrink-0 items-center justify-center" aria-hidden>
                        {st === "done" ? (
                          <span className="flex h-4 w-4 items-center justify-center rounded-full bg-brand text-white">
                            <CheckIcon size={9} />
                          </span>
                        ) : (
                          <span className={`h-2 w-2 rounded-full ${st === "locked" ? "border border-muted/70" : "border border-action"}`} />
                        )}
                      </span>
                      <span className={`t-small flex-1 ${here ? "" : "text-muted"}`}>{s.name}</span>
                      <span className="sr-only">(optional)</span>
                    </>
                  ) : (
                    <>
                      <StepDot state={st} />
                      <span className="flex-1">{s.name}</span>
                      {st === "locked" && (
                        <svg aria-hidden width="12" height="12" viewBox="0 0 12 12" className="text-muted">
                          <rect x="2" y="5.5" width="8" height="5.5" rx="1" fill="none" stroke="currentColor" strokeWidth="1.3" />
                          <path d="M4 5.5V4a2 2 0 0 1 4 0v1.5" fill="none" stroke="currentColor" strokeWidth="1.3" />
                        </svg>
                      )}
                      {waiting(state?.attention, s.n) > 0 && (
                        <span title="Waiting for you" className="t-caption flex h-5 min-w-5 items-center justify-center rounded-full bg-flag-bar px-1.5 font-bold text-white">
                          {waiting(state?.attention, s.n)}
                          <span className="sr-only"> waiting for you</span>
                        </span>
                      )}
                      {stale(s.n) && <span title="Something earlier changed" className="h-2 w-2 rounded-full bg-fall-bar" />}
                      {s.n === current && editing ? (
                        <span className="t-caption rounded-full bg-tint px-2 py-0.5 font-semibold text-action">Editing</span>
                      ) : (
                        st === "current" && !here && <NowDot label="Current step" />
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
                        className={`relative flex items-center gap-2.5 rounded-lg px-1.5 py-1.5 ${s.optional ? "ml-5 py-1" : ""} ${here ? "bg-tint font-semibold" : st === "current" ? "font-semibold hover:bg-soft" : st === "locked" ? "text-muted hover:bg-soft" : "hover:bg-soft"}`}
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

    </aside>
    </>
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
