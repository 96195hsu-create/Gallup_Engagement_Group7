"use client";

import { useState } from "react";
import { BottomBar, Button, ButtonLink, Empty, Fold, Panel, StepHeader } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

/** Step 2 of 4: the conversation kit asks questions; it never offers possible causes. */
export default function KitPage() {
  const { m } = useTeam();
  const results = useData(api.results);
  const history = useData(api.history);
  const { run, feedback, pending } = useAction();
  const cards = results?.cards ?? [];
  const [focus, setFocus] = useState<string[] | null>(null);
  const selected = focus ?? cards.map((c) => c.item_id);
  const [minutes, setMinutes] = useState(30);
  const toggle = (id: string) => setFocus(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id]);
  const managerDriven = cards.filter((c) => selected.includes(c.item_id) && c.manager_driven);
  // "Last time on Qxx": the team's latest earlier decision on each selected item (dataset history, shown as written)
  const lastTime = selected
    .map((id) => history?.past_decisions.find((d) => d.issue_focus === id))
    .filter((d): d is NonNullable<typeof d> => Boolean(d));

  return (
    <div className="mx-auto max-w-[980px] space-y-6">
      <StepHeader step={2} title="Prepare the conversation">
        Get an agenda and the questions to ask. Edit anything, then print it or keep it open in the meeting.
      </StepHeader>

      <Panel title="What the conversation is about">
        <fieldset className="flex flex-wrap items-center gap-2">
          <legend className="sr-only">Focus items</legend>
          {cards.length === 0 && <p className="t-small text-muted">Set a business goal on Read results to see this cycle’s three items.</p>}
          {cards.map((c) => (
            <label key={c.item_id} className={`t-small flex min-h-10 cursor-pointer items-center gap-2 rounded-full border px-3 ${selected.includes(c.item_id) ? "border-action bg-tint" : "border-line"}`}>
              <input type="checkbox" checked={selected.includes(c.item_id)} onChange={() => toggle(c.item_id)} className="min-h-0 accent-[var(--action)]" />
              <span className="font-semibold">{c.item_id}</span> {c.label}
            </label>
          ))}
          <label className="t-small ml-auto flex items-center gap-2 text-muted">
            Length
            <select value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} className="px-2 text-ink">
              {[20, 30, 45].map((mins) => <option key={mins} value={mins}>{mins} min</option>)}
            </select>
          </label>
        </fieldset>
        <div className="mt-4">
          <Button busy={pending === "generate_kit"} busyLabel="Generating kit…" onClick={() => run("generate_kit", { focus_items: selected, minutes })}>
            Generate conversation kit
          </Button>
        </div>
        {feedback}
      </Panel>

      <Empty title={m("EMPTY_SCREEN_2")}>Your kit will have an agenda with minutes and the questions to ask the team.</Empty>

      {managerDriven.length > 0 && (
        <Fold title={`Before the meeting: questions for you`} hint={managerDriven.map((c) => c.item_id).join(", ")}>
          <p className="text-muted">
            {managerDriven.map((c) => c.item_id).join(" and ")} depend most on you as manager. The kit will start with a few questions for you to think
            about before the meeting.
          </p>
        </Fold>
      )}
      <Fold title="Gallup guidance">
        <p className="text-muted">Quotes with their source appear here once the Gallup PDFs are loaded.</p>
      </Fold>
      {lastTime.map((d) => (
        <Fold key={d.decision_id} title={`Last time on ${d.issue_focus}`} hint={d.decision_date.slice(0, 4)}>
          <p className="voice text-[1.05rem]">{d.intervention}</p>
          <p className="t-small mt-2 text-muted">Assessed {d.outcome_assessment}. {d.notes}</p>
        </Fold>
      ))}

      <BottomBar next="After the meeting, record what the team decided.">
        <Button onClick={() => window.print()}>Print kit</Button>
        <ButtonLink href="/meeting" primary>I’ve had the meeting</ButtonLink>
      </BottomBar>
    </div>
  );
}
