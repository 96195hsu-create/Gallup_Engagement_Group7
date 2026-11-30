"use client";

import { CycleName } from "@/components/CycleName";
import Link from "next/link";
import { AttentionChips, RemindMe, waiting } from "@/components/ComeBack";
import { CyclesPanel } from "@/components/CycleSwitcher";
import { TrendChart } from "@/components/charts";
import { ArrowIcon, Card, ChangeChip, CheckIcon, Empty, QPill, ROLE_TEXT, TextLink } from "@/components/ui";
import { api } from "@/lib/api";
import { changeKind, year } from "@/lib/format";
import { HREF, currentScreen, type Screen } from "@/lib/flow";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";
import { KIND_BAR } from "@/components/ui";

// The banner points to the step the cycle waits on: the same rule as the sidebar (lib/flow.ts currentScreen; they
// disagreed once a goal was set, 2026-11-29). One green button.
const NEXT: Partial<Record<Screen, { title: string; cta: string }>> = {
  1: { title: "Read the results and set this cycle’s goal", cta: "Read the results" },
  2: { title: "Prepare the team conversation", cta: "Plan the meeting" },
  5: { title: "Record what the team decided", cta: "Record the meeting" },
  6: { title: "Keep the commitments moving", cta: "Open the tracker" },
  7: { title: "Check in with the team", cta: "Open the review" },
};
const HIDDEN = {
  title: "This survey had too few answers to show",
  text: "Fewer than 4 people answered, so the app keeps the results hidden to protect them. You can still talk with the team, and look back at what you did before.",
  href: "/history",
  cta: "See what we did before",
};
const EDITING = { title: "Finish your edit", text: "Later steps are locked until you confirm it again, or cancel it.", cta: "Go to the edit" };

// The phase (0 to 3) each step belongs to, as in the sidebar; 4 = every phase is done.
const PHASE_OF: Record<Screen, number> = { 1: 0, 2: 1, 3: 1, 4: 1, 5: 2, 6: 3, 7: 3 };

type PhaseState = "done" | "now" | "later";

// What each phase is for, in a line and a picture: together the four say what the product does.
const ABOUT = [
  { name: "Learn", does: "See what matters most", icon: "M5 27V17M13 27V9M21 27v-7M29 27V5" },
  { name: "Meet", does: "Talk it over with the team", icon: "M4 6h17v12H12l-5 5v-5H4zM25 12h5v12h-3v5l-5-5h-7" },
  { name: "Commit", does: "Agree who does what", icon: "M8 6h18v24H8zM13 3h8v6h-8zM12 19l4 4 7-8" },
  { name: "Fulfill", does: "Follow through, then review", icon: "M8 31V4M8 6h20l-5 6 5 6H8" },
];

/** One stop on the path: a large picture on the line, its name and what it is for. Done: green, checked; now: green
 *  with a halo and "You are here"; later: an outline. */
function Phase({ i, state }: { i: number; state: PhaseState }) {
  const { name, does, icon } = ABOUT[i];
  return (
    <li aria-current={state === "now" ? "step" : undefined} className="relative flex items-center gap-4 sm:flex-col sm:gap-0 sm:text-center">
      {/* the line from the stop before */}
      {i > 0 && <span aria-hidden className={`absolute right-1/2 top-[3.75rem] hidden h-1 w-full sm:block ${state === "later" ? "bg-line" : "bg-brand"}`} />}
      <span className="hidden h-8 items-start sm:flex">{state === "now" && <span className="rounded-full bg-brand px-3 py-0.5 text-[0.9375rem] font-bold text-white">You are here</span>}</span>
      <span
        className={`relative z-10 flex h-16 w-16 shrink-0 items-center justify-center rounded-full border-4 ${
          state === "later" ? "border-line bg-surface text-muted" : state === "now" ? "border-brand bg-brand text-white ring-[6px] ring-tint" : "border-brand bg-tint text-action"
        }`}
      >
        <svg width="30" height="30" viewBox="0 0 34 34" aria-hidden fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><path d={icon} /></svg>
        {state === "done" && (
          <span className="absolute -bottom-1 -right-1 flex h-6 w-6 items-center justify-center rounded-full bg-brand text-white ring-2 ring-surface" role="img" aria-label="done">
            <CheckIcon size={13} />
          </span>
        )}
      </span>
      <div className="sm:mt-3">
        <h3 className={`text-[1.375rem] font-bold leading-tight ${state === "now" ? "text-action" : ""}`}>
          {i + 1} {name}
        </h3>
        <p className="text-[1.0625rem] leading-snug">{does}</p>
      </div>
    </li>
  );
}

// the pictures of the three facts below the path, and the row colours of the items (the step 1 colours)
const FACT_ICON = {
  goal: "M16 3a13 13 0 1 0 0 26 13 13 0 0 0 0-26M16 9a7 7 0 1 0 0 14 7 7 0 0 0 0-14M16 15v2",
  items: "M12 8h16M12 16h16M12 24h16M4 8h1M4 16h1M4 24h1",
  score: "M4 24l8-8 6 5 10-13M21 8h7v7",
};
const SCORE_TEXT = { rise: "text-rise", fall: "text-flag", flag: "text-flag", none: "" } as const;
const ROW = { strength: "border-brand bg-rise-bg", opportunity: "border-opp-bar bg-fall-bg" } as const;

/** The name of a fact, above its value. */
function Fact({ icon, empty = false, children }: { icon: keyof typeof FACT_ICON; empty?: boolean; children: React.ReactNode }) {
  return (
    <h2 className="flex items-center gap-2 text-[1.0625rem] font-semibold">
      <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${empty ? "bg-chip text-muted" : "bg-ink text-white"}`}>
        <svg width="15" height="15" viewBox="0 0 32 32" aria-hidden fill="none" stroke="currentColor" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round"><path d={FACT_ICON[icon]} /></svg>
      </span>
      {children}
    </h2>
  );
}

/** Home (was "Dashboard"): your next step, this cycle at a glance, one trend. Read-only; no model call. */
export default function Home() {
  const { state } = useTeam();
  const results = useData(api.results);
  const scores = useData(api.scores);
  const history = useData(api.history);
  const stage = state?.cycle.stage ?? 0;
  const screen = currentScreen(stage);
  const step = { ...NEXT[screen]!, text: "", href: HREF[screen] };
  const next =
    state?.cycle.reopened_from != null
      ? { ...step, ...EDITING }
      : stage <= 1 && results?.hidden
        ? HIDDEN // a team with too few answers: say so first, and what can still be done
        : stage === 1
          ? { ...step, title: "Read the three items to talk about" }
          : stage === 6
            ? { ...step, title: "This cycle is ready to finish", cta: "Finish or keep going" }
            : step;
  // back after a while: the band says what is past its date first (the same step, so the sidebar agrees)
  const waits = state?.attention ?? [];
  const first = waits[0];
  const overdue = waiting(waits) > 0;
  const title =
    state?.cycle.reopened_from == null && first?.kind === "review" && overdue
      ? "Check in with the team"
      : state?.cycle.reopened_from == null && first?.kind === "commitments"
        ? "Update the late commitments"
        : next.title;
  const now = stage === 6 ? 4 : PHASE_OF[screen];
  const phase = (i: number): PhaseState => (i < now ? "done" : i === now ? "now" : "later");
  const cards = stage >= 1 ? results?.cards ?? [] : [];
  const flagged = cards.find((c) => c.decline);
  const focusId = flagged?.item_id;

  const trend = scores?.years.map((y) => ({
    x: year(y.survey_id),
    value: y.hidden ? null : focusId ? y.items[focusId]?.mean ?? null : y.overall,
  }));
  const shownYears = scores?.years.filter((y) => !y.hidden) ?? [];
  const latestYear = shownYears[shownYears.length - 1];
  const prevYear = shownYears[shownYears.length - 2];
  const nextSurvey = scores ? String(Number(year(scores.years[scores.years.length - 1].survey_id)) + 1) : undefined;
  const focusChange = focusId ? results?.items?.find((i) => i.item_id === focusId) : null;
// the score's number and line share one colour: better green, worse red (rule D)
  const shownKind = changeKind(focusId ? latestYear?.items[focusId]?.change : latestYear?.overall_change, Boolean(focusChange?.decline));
  const better = state?.metrics.find((m) => m.metric_id === state.goal?.metric_id)?.better;
  // the cycle before: its result one click away, and an item worked on again says so (user 2026-11-30)
  const last = history?.cycles.find((c) => c.status === "closed");
  const lastPromised = last?.commitments?.length ?? 0;
  const lastDone = (last?.commitments ?? []).filter((x) => x.tracked === "done").length;
  const before = last?.meeting?.focus_items ?? [];
  const focus = state?.cycles.find((c) => c.selected)?.focus_items ?? [];

  return (
    <div className="mx-auto w-full max-w-[1120px] space-y-3 pb-4">
      {/* which cycle this is, with Rename, like every step page (the closed-cycle note said it in a sentence) */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <CycleName />
          {last && lastPromised > 0 && (
            <Link href={`/done?cycle=${last.cycle_id}`} className="inline-flex min-h-9 items-center gap-2 rounded-full border border-line bg-surface px-3 font-semibold hover:bg-tint">
              <span className="flex h-5 w-5 items-center justify-center rounded-full bg-brand text-white"><CheckIcon size={11} /></span>
              Cycle {last.cycle_number}: {lastDone} of {lastPromised} done
            </Link>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
          <TextLink href="/about">About this app</TextLink>
          <CyclesPanel />
        </div>
      </div>
      {/* three answers from top to bottom: what this is, where the cycle stands, what to do now (user 2026-11-29) */}
      <section className="overflow-hidden rounded-[10px] border border-line bg-surface">
        <div className="bg-bar px-8 py-4 text-white">
          <h1 className="text-[2rem] font-bold leading-[1.1] tracking-tight md:text-[2.5rem]">Turn survey results into team action</h1>
          <p className="mt-1.5 text-[1.1875rem] leading-snug">Read your team’s Q12 results, talk about them, agree on actions, and follow through.</p>
        </div>
        <h2 className="sr-only">This cycle at a glance</h2>
        <ol className="grid gap-6 px-6 pb-4 pt-3 sm:grid-cols-4 sm:gap-0">
          {ABOUT.map((a, i) => (
            <Phase key={a.name} i={i} state={phase(i)} />
          ))}
        </ol>
        <div className={`flex flex-wrap items-center justify-between gap-x-8 gap-y-4 border-t border-line px-8 py-3.5 ${overdue ? "bg-fall-bg" : "bg-tint"}`}>
          <div className="min-w-[min(100%,300px)] flex-1">
            <p className={`text-[1rem] font-bold leading-snug ${overdue ? "text-fall" : "text-action"}`}>Next step</p>
            <p className="text-[1.5rem] font-bold leading-tight">{title}</p>
            {next.text && <p className="mt-1">{next.text}</p>}
            <AttentionChips list={waits} />
          </div>
          <div className="flex flex-wrap items-center gap-3">
          <RemindMe />
          <Link href={next.href} className="press inline-flex min-h-12 items-center gap-3 rounded-lg bg-brand px-7 text-[1.25rem] font-bold text-white hover:bg-rise">
            {next.cta}
            <ArrowIcon />
          </Link>
          </div>
        </div>
      </section>

      <div className="grid gap-3 lg:grid-cols-[0.75fr_1fr_1.3fr]">
        {state?.goal ? (
          <Card className="px-5 py-3.5">
            <Fact icon="goal">Business goal</Fact>
            {/* where the number starts and which way it should go */}
            <p className="mt-2 text-[1.25rem] font-bold leading-tight">
              {state.goal.label}
              {state.goal.baseline && <span className="t-small font-normal"> starts at</span>}
            </p>
            {state.goal.baseline && (
              <p className="mt-1.5 flex flex-wrap items-center gap-x-2.5 gap-y-1">
                <span className="text-[2.25rem] font-bold leading-none">{state.goal.baseline}</span>
                {better && (
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-rise-bg px-2.5 py-0.5 font-semibold text-rise">
                    <svg width="13" height="13" viewBox="0 0 16 16" aria-hidden className={better === "higher" ? "rotate-180" : ""}><path d="M8 2v11M3.5 8.5L8 13l4.5-4.5" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" /></svg>
                    {better === "higher" ? "Aim higher" : "Aim lower"}
                  </span>
                )}
              </p>
            )}
            {state?.cycle.next_review_date && <p className="t-small mt-1.5">Review on {state.cycle.next_review_date}</p>}
          </Card>
        ) : (
          // nothing chosen yet: the place it will take, and the way to choose it
          <Link href={`${HREF[1]}#part-goal`} className="press group flex flex-col rounded-[10px] border-2 border-dashed border-brand/50 bg-surface px-5 py-3 hover:bg-tint">
            <Fact icon="goal" empty>Business goal</Fact>
            <span className="flex flex-1 items-center gap-3 py-3">
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-tint text-action group-hover:bg-surface">
                <svg width="22" height="22" viewBox="0 0 16 16" aria-hidden><path d="M8 2v12M2 8h12" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" /></svg>
              </span>
              <span className="text-[1.375rem] font-bold leading-tight text-action">Choose a goal</span>
            </span>
          </Link>
        )}

        {/* SPEC v1.7 6.6: "This cycle's items" = the three ranked items; focus items show only after the meeting record
            is confirmed (Part B stores them) */}
        {cards.length > 0 && (
          <Card className="px-5 py-3.5">
            <Fact icon="items">This cycle’s items</Fact>
            <ul className="mt-2 space-y-1.5">
              {cards.map((c) => {
                const chosen = focus.includes(c.item_id); // the team agreed to work on it (step 5)
                return (
                  <li key={c.item_id} className={`flex items-center gap-2.5 rounded-r-md border-l-4 px-2.5 py-0.5 text-[1.0625rem] ${ROW[c.role]} ${chosen ? "outline-2 outline-opp-bar" : ""}`}>
                    <QPill id={c.item_id} role={c.role} />
                    <span className="min-w-0 flex-1 truncate font-semibold">{scores?.items.find((x) => x.item_id === c.item_id)?.label}</span>
                    <span className={`t-small font-bold ${ROLE_TEXT[c.role]}`}>{chosen ? "Working on" : c.role === "strength" ? "Strength" : before.includes(c.item_id) ? "To improve again" : "To improve"}</span>
                  </li>
                );
              })}
            </ul>
          </Card>
        )}

        {/* before the goal is set: the three places the items will take, in their colours (no item is shown yet) */}
        {cards.length === 0 && results && !results.hidden && (
          <section className="rounded-[10px] border-2 border-dashed border-line bg-surface px-5 py-3">
            <Fact icon="items" empty>This cycle’s items</Fact>
            <ul className="mt-2 space-y-1.5" title="Shown after the goal is chosen">
              {(["strength", "opportunity", "opportunity"] as const).map((role, i) => (
                <li key={i} className={`flex items-center gap-2.5 rounded-r-md border-l-4 px-2.5 py-0.5 ${ROW[role]}`}>
                  <span aria-hidden className={`t-small shrink-0 rounded-full border-2 border-dashed bg-surface px-3 py-0.5 font-bold ${ROLE_TEXT[role]}`}>?</span>
                  <span aria-hidden className={`h-2 flex-1 rounded-full opacity-20 ${role === "strength" ? "bg-brand" : "bg-opp-bar"} ${["mr-10", "mr-14", "mr-6"][i]}`} />
                  <span className={`t-small font-bold ${ROLE_TEXT[role]}`}>{role === "strength" ? "Strength" : "To improve"}</span>
                </li>
              ))}
            </ul>
          </section>
        )}

        {results?.hidden ? (
          <div className="lg:col-span-2 [&>div]:flex [&>div]:h-full [&>div]:items-center [&>div]:justify-center">
            <Empty title={results.hidden_message ?? ""} />
          </div>
        ) : (
          <Card className="px-5 py-3.5">
            <div className="flex items-center justify-between gap-3">
            <Fact icon="score">
              {focusId ? (
                <>
                  <QPill id={focusId} decline /> over time
                </>
              ) : (
                "Engagement score, out of 5"
              )}
            </Fact>
            <TextLink href="/scores">All scores</TextLink>
            </div>
            {/* the number beside its line, so the card is no taller than the other two */}
            <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-2 sm:flex-nowrap">
              {latestYear && (
                <div className="shrink-0 space-y-1.5">
                  <p className={`text-[2.75rem] font-bold leading-none ${SCORE_TEXT[shownKind]}`}>{focusId ? latestYear.items[focusId]?.mean : latestYear.overall}</p>
                  <p className="flex items-center gap-2">
                    <ChangeChip change={focusId ? latestYear.items[focusId]?.change : latestYear.overall_change} decline={Boolean(focusChange?.decline)} large />
                    <span className="t-small">since {prevYear ? year(prevYear.survey_id) : "last survey"}</span>
                  </p>
                </div>
              )}
              {trend && (
                <div className="min-w-[200px] max-w-[300px] flex-1" title={state?.next_value?.replace(/^next value:\s*/i, "Next reading: ")}>
                  <TrendChart
                    points={trend}
                    color={KIND_BAR[shownKind]}
                    next={nextSurvey}
                    width={260}
                    height={100}
                    strong
                    label={focusId ? `${focusId} mean by survey year` : "Engagement, mean of Q01 to Q12, by survey year"}
                  />
                </div>
              )}
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
