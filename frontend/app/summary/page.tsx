"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { Brand } from "@/components/Brand";
import { GoalPath } from "@/components/GoalPath";
import { Button, Card, Empty, QPill, TextLink } from "@/components/ui";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";
import { useItemRoles } from "@/lib/roles";

const STATUS: Record<string, { label: string; cls: string }> = {
  done: { label: "Done", cls: "bg-rise-bg text-rise" },
  in_progress: { label: "In progress", cls: "bg-fall-bg text-fall" },
  not_started: { label: "Not started", cls: "bg-chip text-muted" },
};

/** The cycle on one page to show the team or your own manager (UX review item 16): goal → items → what the team
 *  promised and did → what the team said at the review. Every value comes from the back end; no names, no
 *  individual answers. Print or save as PDF from the browser. */
export default function SummaryPage() {
  return (
    <Suspense fallback={null}>
      <Summary />
    </Suspense>
  );
}

function Summary() {
  const asked = Number(useSearchParams().get("cycle")); // a finished cycle, from its result page
  const roles = useItemRoles();
  const { state } = useTeam();
  const history = useData(api.history);
  const results = useData(api.results);
  if (!history) return null;
  const cycle = history.cycles.find((c) => c.cycle_id === asked) ?? history.cycles.find((c) => c.cycle_id === state?.cycle.cycle_id) ?? history.cycles.find((c) => c.status === "active") ?? history.cycles[0];
  const list = cycle?.commitments ?? [];
  if (!cycle || !list.length)
    return (
      <div className="mx-auto w-full max-w-[860px] pb-12">
        <h1 className="t-title">Cycle summary</h1>
        <Empty title="Nothing to sum up yet.">
          The summary fills in once the meeting record is confirmed. <TextLink href="/meeting">Go to step 5</TextLink>
        </Empty>
      </div>
    );
  const done = list.filter((x) => x.tracked === "done").length;
  const focus = cycle.meeting?.focus_items ?? [];
  const cards = results?.cards ?? [];
  return (
    <div className="mx-auto w-full max-w-[860px] space-y-5 pb-12">
      <div className="no-print flex flex-wrap items-center gap-3">
        <TextLink href="/history">Decision history</TextLink>
        <span className="ml-auto">
          <Button variant="outline" onClick={() => window.print()}>
            Print or save as PDF
          </Button>
        </span>
      </div>
      <Brand tagline />
      <header>
        <h1 className="t-title">{state?.team.team_name} · cycle summary</h1>
        <p className="mt-1 text-muted">
          {cycle.label} · started {cycle.started_on}
          {cycle.meeting?.meeting_date ? ` · team conversation ${cycle.meeting.meeting_date}` : ""}
        </p>
      </header>

      <GoalPath goal={cycle.goals.find((g) => !g.replaced_on)?.label} items={cards} focus={focus} actions={list.length} />

      <Card current className="p-6">
        <div className="flex flex-wrap items-baseline gap-3">
          <h2 className="t-section mr-auto">What the team promised</h2>
          <p className="t-figure">
            {done} of {list.length} done
          </p>
        </div>
        <ul className="mt-3 divide-y divide-line">
          {list.map((x) => {
            const st = STATUS[x.tracked] ?? STATUS.not_started;
            return (
              <li key={x.commitment_id} className="flex flex-wrap items-center gap-3 py-2.5">
                <QPill id={x.item_id} role={roles[x.item_id]} size="sm" />
                <span className="min-w-[12rem] flex-1">{x.text}</span>
                {x.due_date && <span className="t-small text-muted">by {x.due_date}</span>}
                <span className={`t-small rounded-full px-3 py-1 font-semibold ${st.cls}`}>{st.label}</span>
              </li>
            );
          })}
        </ul>
      </Card>

      <Card className="p-6">
        <h2 className="t-section">What the team said at the review</h2>
        {cycle.review?.answer_did_we_do_it || cycle.review?.answer_did_it_help ? (
          <dl className="mt-3 grid gap-4 sm:grid-cols-2">
            <div>
              <dt className="t-caption font-semibold text-muted">Did we do it?</dt>
              <dd className="voice mt-1">{cycle.review.answer_did_we_do_it || "—"}</dd>
            </div>
            <div>
              <dt className="t-caption font-semibold text-muted">Did it help?</dt>
              <dd className="voice mt-1">{cycle.review.answer_did_it_help || "—"}</dd>
            </div>
          </dl>
        ) : (
          <p className="mt-2 text-muted">
            {cycle.next_review_date ? `The review is on ${cycle.next_review_date}.` : "Not reviewed yet."}
          </p>
        )}
      </Card>

      <p className="t-small text-muted">
        Team-level only: no names and no one person&apos;s answers.
      </p>
    </div>
  );
}
