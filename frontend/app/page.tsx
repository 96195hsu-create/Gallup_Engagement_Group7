"use client";

import { Brand } from "@/components/Brand";
import { CycleClosedNote, ManageCycle } from "@/components/ManageCycle";
import { CyclesPanel } from "@/components/CycleSwitcher";
import { TrendChart } from "@/components/charts";
import Link from "next/link";
import { ButtonLink, Card, CheckIcon, Empty, Note, QPill, TextLink } from "@/components/ui";
import { api } from "@/lib/api";
import { changeKind, splitPercentile, year } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";
import { KIND_BAR } from "@/components/ui";

// The banner points to the step the cycle waits on (lib/flow.ts stage 0–6). One green button.
const NEXT = [
  { title: "Read the results and set this cycle’s goal", text: "Choose a business goal, then read the three items to talk about.", href: "/results", cta: "Read the results" },
  { title: "Prepare the team conversation", text: "Get an agenda and the questions to ask.", href: "/kit", cta: "Plan the meeting" },
  { title: "Prepare the team conversation", text: "Check the agenda and the questions, then hold the meeting.", href: "/kit", cta: "Plan the meeting" },
  { title: "Record what the team decided", text: "Add your meeting notes, then check the commitments.", href: "/meeting", cta: "Record the meeting" },
  { title: "Keep the commitments moving", text: "Update statuses and nudge owners before the review.", href: "/track", cta: "Open the tracker" },
  { title: "Check in with the team", text: "Confirm the statuses and record the team’s two answers.", href: "/review", cta: "Open the review" },
  { title: "This cycle is ready to finish", text: "The review is confirmed. Finish this cycle, or keep going for another round.", href: "/review", cta: "Finish or keep going" },
];
const HIDDEN = {
  title: "This survey had too few answers to show",
  text: "Fewer than 4 people answered, so the app keeps the results hidden to protect them. You can still talk with the team, and look back at what you did before.",
  href: "/history",
  cta: "See what we did before",
};
const EDITING = { title: "Finish your edit", text: "Later steps are locked until you confirm it again, or cancel it.", cta: "Go to the edit" };

function Arrow() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden className="hidden shrink-0 self-center text-muted md:block">
      <path d="M3 9h11M10 4.5L14.5 9 10 13.5" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

const VALUE = "text-[1.125rem] font-semibold leading-snug";

// Which tile the cycle is on, per stage: goal, focus items (read, plan), commitments (record), review.
const CURRENT_TILE = [0, 1, 1, 2, 3, 3, 4];

type TileState = "done" | "now" | "later";

/** One stage of the cycle: done (green check), now (green frame, "Now" and the one thing to do), or later (grey). */
function GlanceTile({ label, state, action, children }: { label: string; state: TileState; action?: { href: string; text: string }; children: React.ReactNode }) {
  const frame = { done: "border border-line bg-surface", now: "border-2 border-brand bg-tint/40", later: "border border-dashed border-line bg-soft" }[state];
  return (
    <div className={`flex flex-1 flex-col rounded-lg p-4 ${frame}`}>
      <p className="t-small flex items-center gap-1.5">
        {state === "done" && (
          <span className="flex h-4 w-4 items-center justify-center rounded-full bg-brand text-white" aria-hidden>
            <CheckIcon size={10} />
          </span>
        )}
        <span className={state === "now" ? "font-semibold text-action" : "text-muted"}>{label}</span>
        {state === "now" && <span className="t-caption ml-auto rounded-full bg-brand px-2 py-0.5 font-semibold text-white">Now</span>}
        {state === "done" && <span className="sr-only">done</span>}
      </p>
      <div className={`mt-1 ${state === "later" ? "text-muted" : ""}`}>{children}</div>
      {state === "now" && action && (
        <Link href={action.href} className="t-small mt-auto pt-2 font-semibold text-action hover:underline">
          {action.text} →
        </Link>
      )}
    </div>
  );
}

/** Home (was "Dashboard"): your next step, this cycle at a glance, one trend. Read-only; no model call. */
export default function Home() {
  const { state } = useTeam();
  const results = useData(api.results);
  const scores = useData(api.scores);
  const stage = state?.cycle.stage ?? 0;
  const next =
    state?.cycle.reopened_from != null
      ? { ...NEXT[stage], ...EDITING }
      : stage === 0 && results?.hidden
        ? HIDDEN // a team with too few answers: say so first, and what can still be done
        : NEXT[stage];
  const tile = (i: number): TileState => (i < CURRENT_TILE[stage] ? "done" : i === CURRENT_TILE[stage] ? "now" : "later");
  const action = { href: next.href, text: next.cta };
  const cards = stage >= 1 ? results?.cards ?? [] : [];
  const flagged = cards.find((c) => c.decline);
  const focusId = flagged?.item_id;

  const trend = scores?.years.map((y) => ({
    x: year(y.survey_id),
    value: y.hidden ? null : focusId ? y.items[focusId]?.mean ?? null : y.overall,
  }));
  const nextSurvey = scores ? String(Number(year(scores.years[scores.years.length - 1].survey_id)) + 1) : undefined;
  const focusChange = focusId ? results?.items?.find((i) => i.item_id === focusId) : null;
  const trendColor = focusChange ? KIND_BAR[changeKind(focusChange.change, focusChange.decline)] : "var(--brand)";

  return (
    <div className="mx-auto w-full max-w-[960px] space-y-6 pb-12">
      <Brand size="lg" tagline />
      {/* UX review item 1: the value in one sentence */}
      <p className="-mt-2 text-[1.0625rem]">
        In about 30 minutes you will have an agenda and the questions to take into your team meeting, then a short plan the
        whole team agrees on.
      </p>
      <CycleClosedNote />
      <section className="relative flex flex-wrap items-center gap-6 overflow-hidden rounded-[10px] bg-bar px-8 py-8 text-white">
        <span className="absolute inset-y-0 left-0 w-2 bg-brand" aria-hidden />
        <div className="min-w-[min(100%,300px)] flex-1">
          <span className="t-small inline-flex rounded-full bg-[#7fd1a5] px-3 py-0.5 font-semibold text-ink">Your next step</span>
          <h1 className="mt-3 text-[1.75rem] font-bold leading-tight">{next.title}</h1>
          <p className="mt-2 text-white/80">
            {next.text}
            {state?.cycle.next_review_date && ` Review with the team on ${state.cycle.next_review_date}.`}
          </p>
        </div>
        <ButtonLink href={next.href} variant="primary" icon="arrow">
          {next.cta}
        </ButtonLink>
      </section>

      {/* judges: make the Q12 results visible on the home page (every number formatted by the back end) */}
      {results && !results.hidden && results.overall && (
        <Card className="p-6">
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <h2 className="t-section">Your Q12 results · {year(results.survey_id)}</h2>
            <TextLink href="/results">Read the results</TextLink>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-4">
            <div className="rounded-lg bg-soft px-4 py-3">
              <p className="t-caption font-semibold uppercase tracking-wide text-muted">Overall engagement</p>
              <p className="t-figure mt-1">{results.overall.mean}</p>
              <p className="t-small text-muted">
                {results.overall.change} since last survey · {splitPercentile(results.overall.percentile_text)[0]} percentile among teams in this company (Synthetic Benchmark)
              </p>
            </div>
            {cards.map((c) => (
              <div key={c.item_id} className={`rounded-lg border-2 px-4 py-3 ${c.role === "strength" ? "border-brand" : "border-fall-bar"}`}>
                <p className="flex items-center gap-2">
                  <QPill id={c.item_id} size="sm" decline={c.decline} rise={c.role === "strength"} />
                  <span className="t-caption font-semibold uppercase tracking-wide text-muted">{c.role === "strength" ? "Strength" : "Room to grow"}</span>
                </p>
                <p className="mt-1 font-semibold">{c.label}</p>
                <p className="t-small text-muted">
                  {c.mean} · {c.change} since last survey
                </p>
              </div>
            ))}
          </div>
          {/* UX review item 15: all 12 items at a glance, coloured by how they compare with the company's other teams */}
          {!!results.items?.length && (
            <div className="mt-4" role="img" aria-label="All 12 items by comparison with the other teams in this company">
              <div className="grid grid-cols-6 gap-1 sm:grid-cols-12">
                {results.items
                  .filter((i) => i.item_id !== "Q00")
                  .map((i) => (
                    <span
                      key={i.item_id}
                      title={`${i.item_id} ${i.label}: ${i.mean}, ${i.percentile_text}`}
                      className={`t-caption rounded px-1 py-1.5 text-center font-semibold ${
                        i.band === "High" ? "bg-tint text-action" : i.band === "Low" ? "bg-fall-bg text-fall" : "bg-soft text-muted"
                      }`}
                    >
                      {i.item_id}
                    </span>
                  ))}
              </div>
              <p className="t-caption mt-1 text-muted">Green: ahead of most teams in this company · amber: behind most · grey: in the middle</p>
            </div>
          )}
          <p className="t-small mt-3 text-muted">
            {results.n} of {results.eligible} responded{results.response_rate ? ` (${results.response_rate})` : ""} · {results.synthetic_benchmark_note}
          </p>
        </Card>
      )}

      <CyclesPanel />

      <Card className="p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="t-section">This cycle at a glance</h2>
          <ManageCycle />
        </div>
        <div className="flex flex-col gap-3 md:flex-row">
          <GlanceTile label="Goal" state={tile(0)} action={action}>
            <p className={VALUE}>{state?.goal?.label ?? "Not set"}</p>
            {state?.goal?.baseline && <p className="t-small text-muted">from {state.goal.baseline}</p>}
          </GlanceTile>
          <Arrow />
          {/* SPEC v1.7 6.6: "This cycle's items" = the three ranked items; focus items show only after the meeting
              record is confirmed (Part B stores them) */}
          <GlanceTile label="This cycle’s items" state={tile(1)} action={action}>
            {cards.length ? (
              <div className="mt-1 flex flex-wrap gap-1.5">
                {cards.map((c) => (
                  <QPill key={c.item_id} id={c.item_id} decline={c.decline} rise={c.role === "strength"} />
                ))}
              </div>
            ) : (
              // while the results load after a goal is set, say nothing rather than "Not yet"
              <p className={VALUE}>{stage >= 1 && !results ? "…" : "Not yet"}</p>
            )}
          </GlanceTile>
          <Arrow />
          <GlanceTile label="Commitments" state={tile(2)} action={action}>
            <p className={VALUE}>{stage >= 4 ? "Agreed" : "None yet"}</p>
          </GlanceTile>
          <Arrow />
          <GlanceTile label="Review" state={tile(3)} action={action}>
            <p className={VALUE}>{state?.cycle.next_review_date ?? "Not set"}</p>
          </GlanceTile>
        </div>
      </Card>

      {results?.hidden ? (
        <Empty title={results.hidden_message ?? ""} />
      ) : (
        <Card className="grid gap-6 p-6 md:grid-cols-[1fr_1.1fr] md:items-center">
          <div>
            <h2 className="t-section flex items-center gap-2">
              {focusId ? (
                <>
                  <QPill id={focusId} decline /> over time
                </>
              ) : (
                "Engagement over time"
              )}
            </h2>
            <p className="t-small mt-2 text-muted">
              {focusId ? "" : "Mean of Q01–Q12 · "}
              {state?.next_value}
            </p>
            <p className="mt-3">
              <TextLink href="/scores">All scores</TextLink>
            </p>
          </div>
          {trend && (
            <TrendChart
              points={trend}
              color={trendColor}
              next={nextSurvey}
              label={focusId ? `${focusId} mean by survey year` : "Engagement, mean of Q01 to Q12, by survey year"}
            />
          )}
        </Card>
      )}

      {/* UX review item 27: who can see what */}
      <Note>
        Only you see this team&apos;s page. Team members see only the form and the team check, never other people&apos;s answers.
        Nothing goes to HR or your own manager unless you share the cycle summary. <TextLink href="/about">About this app</TextLink>
      </Note>
    </div>
  );
}
