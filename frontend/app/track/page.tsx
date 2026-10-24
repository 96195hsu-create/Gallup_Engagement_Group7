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
  const { state, m } = useTeam();
  // Template text with its blanks shown in brackets (SPEC v1.7 6.4). Previews only: no code path sends anything.
  const blank = (t: string) => t.replace(/\{(\w+)\}/g, (_, k: string) => `[${k}]`);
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
        <Empty title={m("EMPTY_STEP_6")}>Not started / In progress / Done, per commitment.</Empty>
        <Note>{m("TRACK_NOTE")}</Note>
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
        <ul className="t-small mt-4 space-y-1.5 rounded-lg bg-soft px-4 py-3">
          <li>
            <span className="text-muted">7 and 1 days before · </span>
            {blank(m("REMINDER_OWNER"))}
          </li>
          <li>
            <span className="text-muted">Overdue · </span>
            {blank(m("REMINDER_OVERDUE"))}
          </li>
          <li>
            <span className="text-muted">Monday summary · </span>
            {blank(m("MONDAY_SUMMARY"))}
          </li>
        </ul>
        <Note>{m("REMINDERS_NOTE")}</Note>
      </TaskCard>
    </Page>
  );
}
