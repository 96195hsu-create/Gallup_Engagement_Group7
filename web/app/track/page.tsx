"use client";

import { useState } from "react";
import { ActionBar, ButtonLink, CheckIcon, Empty, Note, Page, PageHeader, TaskCard } from "@/components/ui";
import { useTeam } from "@/lib/team";

const TO_OWNERS = ["7 days before", "1 day before", "Overdue"];
const TO_YOU = ["Monday summary"];

function Toggle({ label, on, onClick }: { label: string; on: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      aria-pressed={on}
      onClick={onClick}
      className={`press t-small inline-flex min-h-9 cursor-pointer items-center gap-1.5 rounded-full px-3 font-semibold ${
        on ? "border border-action bg-tint text-action" : "border border-line bg-surface text-muted"
      }`}
    >
      {on && <CheckIcon />}
      {label}
    </button>
  );
}

/** Step 6 of 7: the only place with statuses, due countdowns and reminders (ui_reference M).
 *  Statuses here are provisional; only Confirm review writes the official status. Nothing is sent in Demo 0. */
export default function TrackPage() {
  const { state } = useTeam();
  const [on, setOn] = useState<Record<string, boolean>>(Object.fromEntries([...TO_OWNERS, ...TO_YOU].map((k) => [k, true])));
  const toggle = (k: string) => setOn((s) => ({ ...s, [k]: !s[k] }));
  const review = state?.cycle.next_review_date;

  return (
    <Page
      bar={
        <ActionBar next={review ? `Check in with the team on ${review}` : "Check in with the team at the review"}>
          <ButtonLink href="/review" variant="primary" icon="arrow">
            Open the review
          </ButtonLink>
        </ActionBar>
      }
    >
      <PageHeader step={6} title="Track the commitments" pills={<span className="t-small rounded-full border border-line px-2.5 py-0.5 font-semibold text-muted">Reminders show in the app only</span>}>
        Keep statuses current and nudge owners in time.
      </PageHeader>

      <TaskCard n={1} title="Keep statuses up to date" status={(state?.cycle.step ?? 0) === 4 ? "now" : "todo"}>
        <Empty title="No commitments yet.">
          They appear here after you confirm the meeting record in step 5, each with its owner, a due countdown and Not started / In progress / Done.
        </Empty>
        <Note>Shows what was done, not whether it worked. The team confirms each status at the review.</Note>
      </TaskCard>

      <TaskCard n={2} title="Reminders">
        <div className="flex flex-wrap items-center gap-2">
          <span className="mr-1">To owners:</span>
          {TO_OWNERS.map((k) => (
            <Toggle key={k} label={k} on={on[k]} onClick={() => toggle(k)} />
          ))}
          <span className="ml-4 mr-1">To you:</span>
          {TO_YOU.map((k) => (
            <Toggle key={k} label={k} on={on[k]} onClick={() => toggle(k)} />
          ))}
        </div>
        <Note>Fixed wording, not written by the model. You see each reminder before it goes out. The demo shows reminders in the app only and sends nothing.</Note>
      </TaskCard>
    </Page>
  );
}
