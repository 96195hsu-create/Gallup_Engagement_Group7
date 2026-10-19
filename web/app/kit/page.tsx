"use client";

import { useState } from "react";
import { LinkedItems } from "@/components/linked";
import { ActionBar, Button, ButtonLink, Empty, Fold, Page, PageHeader, QPill, TaskCard } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

/** Step 2 of 7: the conversation kit asks questions; it never offers possible causes. */
export default function KitPage() {
  const { m, state } = useTeam();
  const results = useData(api.results);
  const history = useData(api.history);
  const { run, feedback, pending } = useAction();
  const cards = (state?.cycle.step ?? 0) >= 1 ? results?.cards ?? [] : [];
  const [minutes, setMinutes] = useState(30);
  const selected = cards.map((c) => c.item_id);
  const managerDriven = cards.filter((c) => c.manager_driven);
  // "Last time on Qxx": the team's latest earlier decision on each picked item (dataset history, shown as written)
  const lastTime = selected
    .map((id) => history?.past_decisions.find((d) => d.issue_focus === id))
    .filter((d): d is NonNullable<typeof d> => Boolean(d));

  return (
    <Page
      bar={
        <ActionBar next="After the meeting, add your notes">
          <Button variant="dark" onClick={() => window.print()}>
            Print kit
          </Button>
          <ButtonLink href="/meeting" variant="primary" icon="arrow">
            Record the meeting
          </ButtonLink>
        </ActionBar>
      }
    >
      <PageHeader step={2} title="Prepare the conversation">
        Check the agenda and the questions. Edit anything, then take it into the meeting.
      </PageHeader>

      {cards.length ? (
        <LinkedItems cards={cards} />
      ) : (
        <Empty title="Set a business goal in step 1 to see this cycle’s three items." />
      )}

      <TaskCard
        n={1}
        title="Check the agenda"
        status={cards.length ? "now" : "todo"}
        aside={
          <label className="t-small flex items-center gap-2 text-muted">
            Length
            <select value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} className="px-3 text-[1rem] text-ink">
              {[20, 30, 45].map((mins) => (
                <option key={mins} value={mins}>
                  {mins} minutes
                </option>
              ))}
            </select>
          </label>
        }
      >
        <Empty title={m("EMPTY_SCREEN_2")}>Your kit will have an agenda with minutes for each part and the questions to ask the team.</Empty>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Button variant="outline" busy={pending === "generate_kit"} busyLabel="Generating kit…" onClick={() => run("generate_kit", { focus_items: selected, minutes })}>
            Generate conversation kit
          </Button>
          <span className="t-small text-muted">Uses the three items above and the length you chose.</span>
        </div>
        {feedback}
      </TaskCard>

      <TaskCard n={2} title="Check the questions you’ll ask">
        <p className="t-small text-muted">Project-authored questions appear here as an AI draft once the kit is generated. Edit any of them.</p>
        <div className="mt-4 flex items-start gap-3 rounded-lg border border-dashed border-[#b9bbb8] px-4 py-3">
          <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden className="mt-1 shrink-0 text-muted">
            <path d="M8 2.5a5.5 5.5 0 1 1-2.6 10.35L2.5 13.5l.75-2.6A5.5 5.5 0 0 1 8 2.5z" stroke="currentColor" strokeWidth="1.4" fill="none" strokeLinejoin="round" />
          </svg>
          <p className="t-small text-muted">
            <span className="font-semibold text-ink">Questions from the team</span> · coming soon. In Demo 1, questions from the pre-meeting form appear here,
            marked “From the team”.
          </p>
        </div>
      </TaskCard>

      {managerDriven.length > 0 && (
        <Fold title={`Before the meeting: questions for you`} hint={managerDriven.map((c) => c.item_id).join(", ")}>
          <p className="text-muted">
            {managerDriven.map((c) => c.item_id).join(" and ")} depend most on you as manager. The kit starts with a few questions for you to think about before
            the meeting.
          </p>
        </Fold>
      )}
      <Fold title="Gallup guidance">
        <p className="text-muted">Quotes with their source appear here once the kit is generated.</p>
      </Fold>
      {lastTime.map((d) => (
        <Fold
          key={d.decision_id}
          title={
            <span className="flex items-center gap-2">
              Last time on <QPill id={d.issue_focus} size="sm" />
            </span>
          }
          hint={d.decision_date}
        >
          <p className="voice text-[1.0625rem]">{d.intervention}</p>
          <p className="t-small mt-2 text-muted">{d.notes}</p>
        </Fold>
      ))}
    </Page>
  );
}
