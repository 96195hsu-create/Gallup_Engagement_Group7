"use client";

import { TrendChart } from "@/components/charts";
import { ButtonLink, Card, ChangeChip, Empty, Note, QPill, TextLink } from "@/components/ui";
import { api } from "@/lib/api";
import { changeKind, year } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";
import { KIND_BAR } from "@/components/ui";

// The banner points to the step the cycle waits on (SPEC cycles.step 0–5). One green button.
const NEXT = [
  { title: "Read the results and set this cycle’s goal", text: "Choose a business goal, then read the three items to talk about.", href: "/results", cta: "Read the results" },
  { title: "Prepare the team conversation", text: "Get an agenda and the questions to ask.", href: "/kit", cta: "Plan the meeting" },
  { title: "Prepare the team conversation", text: "Check the agenda and the questions, then hold the meeting.", href: "/kit", cta: "Plan the meeting" },
  { title: "Record what the team decided", text: "Add your meeting notes, then check the commitments.", href: "/meeting", cta: "Record the meeting" },
  { title: "Keep the commitments moving", text: "Update statuses and nudge owners before the review.", href: "/track", cta: "Open the tracker" },
  { title: "Choose the next step with your team", text: "Keep going, adjust the plan, or pick a new focus.", href: "/review", cta: "Open the review" },
];

function Arrow() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden className="hidden shrink-0 self-center text-muted md:block">
      <path d="M3 9h11M10 4.5L14.5 9 10 13.5" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function GlanceTile({ label, children, tone = "plain" }: { label: string; children: React.ReactNode; tone?: "plain" | "flag" | "green" }) {
  const style = { plain: "bg-soft", flag: "border-2 border-flag-bar bg-flag-row", green: "bg-tint" }[tone];
  return (
    <div className={`flex-1 rounded-lg p-4 ${style}`}>
      <p className={`t-small ${tone === "green" ? "text-action" : "text-muted"}`}>{label}</p>
      <div className="mt-1">{children}</div>
    </div>
  );
}

/** Home (was "Dashboard"): your next step, this cycle at a glance, one trend. Read-only; no model call. */
export default function Home() {
  const { state } = useTeam();
  const results = useData(api.results);
  const scores = useData(api.scores);
  const step = state?.cycle.step ?? 0;
  const next = NEXT[step];
  const cards = step >= 1 ? results?.cards ?? [] : [];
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
      <section className="relative flex flex-wrap items-center gap-6 overflow-hidden rounded-[10px] bg-bar px-8 py-8 text-white">
        <span className="absolute inset-y-0 left-0 w-2 bg-brand" aria-hidden />
        <div className="min-w-0 flex-1">
          <span className="t-small inline-flex rounded-full bg-[#7fd1a5] px-3 py-0.5 font-semibold text-ink">Your next step</span>
          <h1 className="mt-3 text-[2rem] font-bold leading-tight">{next.title}</h1>
          <p className="mt-2 text-white/80">
            {next.text}
            {state?.cycle.next_review_date && ` Review with the team on ${state.cycle.next_review_date}.`}
          </p>
        </div>
        <ButtonLink href={next.href} variant="primary" icon="arrow">
          {next.cta}
        </ButtonLink>
      </section>

      <Card className="p-6">
        <h2 className="t-section mb-4">This cycle at a glance</h2>
        <div className="flex flex-col gap-3 md:flex-row">
          <GlanceTile label="Business goal">
            {state?.goal ? (
              <>
                <p className="text-[1.25rem] font-semibold">{state.goal.label}</p>
                <p className="t-small">Starting at {state.goal.baseline ?? "—"}</p>
              </>
            ) : (
              <>
                <p className="text-[1.25rem] font-semibold">Not set</p>
                <p className="t-small text-muted">Set it in step 1.</p>
              </>
            )}
          </GlanceTile>
          <Arrow />
          <GlanceTile label="Linked Q12 items, picked from the results" tone={flagged ? "flag" : "plain"}>
            {cards.length ? (
              <>
                <div className="flex flex-wrap gap-1.5">
                  {cards.map((c) => (
                    <QPill key={c.item_id} id={c.item_id} decline={c.decline} />
                  ))}
                </div>
                {flagged ? (
                  <>
                    <p className="voice mt-2 text-[1.0625rem] leading-snug">{flagged.text}</p>
                    <p className="t-small mt-1 flex items-center gap-2">
                      {flagged.mean} <ChangeChip change={flagged.change} decline /> since the last survey
                    </p>
                  </>
                ) : (
                  <p className="t-small mt-2">The team picks one in the meeting.</p>
                )}
              </>
            ) : (
              <p className="t-small text-muted">Appear after you set the goal.</p>
            )}
          </GlanceTile>
          <Arrow />
          <GlanceTile label="Commitments">
            <p className="text-[1.25rem] font-semibold">{step >= 4 ? "Agreed" : "None yet"}</p>
            <p className="t-small text-muted">{step >= 4 ? "See them in the tracker." : "Agreed in the team meeting."}</p>
          </GlanceTile>
          <Arrow />
          <GlanceTile label="Review" tone={state?.cycle.next_review_date ? "green" : "plain"}>
            <p className="text-[1.25rem] font-semibold">{state?.cycle.next_review_date ?? "Not scheduled"}</p>
            <p className="t-small text-muted">{state?.cycle.next_review_date ? "With the team" : "Set when you confirm the meeting."}</p>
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
            <p className="mt-2 text-muted">
              {focusId
                ? `The next ${focusId} value arrives with the ${nextSurvey} survey. Until then the review relies on what the team did and said.`
                : `Mean of Q01 to Q12 for this team. The next value arrives with the ${nextSurvey ?? "next"} survey.`}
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

      <Note>One team only. No comparisons with other teams and no splits by people.</Note>
    </div>
  );
}
