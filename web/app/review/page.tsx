"use client";

import { useState } from "react";
import { Button, Empty, Note, PageTitle, Panel } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { useTeam } from "@/lib/team";

/** Screen 4: Review. Evidence is described side by side and never presented as cause. */
export default function ReviewPage() {
  const { state, m } = useTeam();
  const { run, feedback, pending } = useAction();
  const [didWeDoIt, setDidWeDoIt] = useState("");
  const [didItHelp, setDidItHelp] = useState("");
  const [heldDate, setHeldDate] = useState("");
  const [newDate, setNewDate] = useState("");
  const body = () => ({
    held_date: heldDate || state?.demo_today,
    answer_did_we_do_it: didWeDoIt,
    answer_did_it_help: didItHelp,
    statuses: {},
  });
  const step = state?.cycle.step ?? 0;

  return (
    <div className="mx-auto max-w-[1080px] space-y-6">
      <PageTitle
        title="Review"
        subtitle={state?.cycle.next_review_date ? `Next check-in on ${state.cycle.next_review_date}.` : "A five to ten minute check-in with the team."}
        aside={
          <div className="flex items-center gap-2">
            <input type="date" value={newDate} min={state?.demo_today} onChange={(e) => setNewDate(e.target.value)} aria-label="New review date" className="t-small px-3 py-1.5" />
            <Button busy={pending === "reschedule_review"} onClick={() => run("reschedule_review", { date: newDate || null })}>Reschedule review</Button>
          </div>
        }
      />

      {/* SPEC 6.3 EMPTY_SCREEN_4, word for word */}
      <Empty title={m("EMPTY_SCREEN_4")}>Each commitment will appear here so the team can mark it done, partly done or not done.</Empty>

      <label className="t-small flex items-center gap-2 text-muted">
        Held on
        <input type="date" value={heldDate || state?.demo_today || ""} onChange={(e) => setHeldDate(e.target.value)} className="px-3 py-1.5 text-ink" />
      </label>

      <div className="grid grid-cols-2 gap-6">
        <Panel title="Did we do what we said?">
          <textarea value={didWeDoIt} onChange={(e) => setDidWeDoIt(e.target.value)} rows={4} aria-label="Did we do what we said?" placeholder="The team's answer, in their words." className="voice w-full resize-none p-4 text-[1rem]" />
        </Panel>
        <Panel title="Did it make a difference?">
          <textarea value={didItHelp} onChange={(e) => setDidItHelp(e.target.value)} rows={4} aria-label="Did it make a difference?" placeholder="The team's answer, in their words." className="voice w-full resize-none p-4 text-[1rem]" />
        </Panel>
      </div>

      <Panel title="What we know so far">
        <div className="grid grid-cols-3 gap-6">
          <div>
            <h3 className="t-small font-semibold">What we did</h3>
            <p className="t-small mt-1 text-muted">Each commitment&apos;s status.</p>
          </div>
          <div>
            <h3 className="t-small font-semibold">What the team noticed</h3>
            <p className="t-small mt-1 text-muted">The team&apos;s two answers above.</p>
          </div>
          <div>
            <h3 className="t-small font-semibold">{state?.goal?.label ?? "Goal"}</h3>
            <p className="t-small mt-1 text-muted">
              {state?.goal ? `${state.goal.baseline ?? "—"} at the start. ${m("NEXT_QUARTERLY_UPDATE")}.` : "Set a goal on Results first."}
            </p>
          </div>
        </div>
        <Note>{m("EVIDENCE_NOTE")}</Note>
      </Panel>

      <div className="flex justify-end gap-3">
        <Button busy={pending === "save_review_draft"} onClick={() => run("save_review_draft", body())}>Save review draft</Button>
        <Button busy={pending === "draft_review_summary"} onClick={() => run("draft_review_summary", body())}>Draft review summary</Button>
        <Button busy={pending === "confirm_review"} primary onClick={() => run("confirm_review", body())}>
          Confirm review
        </Button>
      </div>

      {step === 5 && (
        <Panel title="What next?">
          <div className="flex gap-3">
            <Button busy={pending === "keep_going"} onClick={() => run("keep_going")}>Keep going</Button>
            <Button busy={pending === "adjust_plan"} onClick={() => run("adjust_plan")}>Adjust the plan</Button>
            <Button busy={pending === "new_focus"} onClick={() => run("new_focus")}>New focus</Button>
            <Button busy={pending === "change_goal"} onClick={() => run("change_goal")}>Change goal</Button>
          </div>
        </Panel>
      )}
      {feedback}
    </div>
  );
}
