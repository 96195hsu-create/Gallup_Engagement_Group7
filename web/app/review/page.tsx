"use client";

import { useState } from "react";
import { BottomBar, Button, Empty, Fold, Note, Panel, StepHeader } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { useTeam } from "@/lib/team";

/** Step 4 of 4 (SPEC steps 4 and 5): evidence side by side, never presented as cause. */
export default function ReviewPage() {
  const { state, m } = useTeam();
  const { run, feedback, pending } = useAction();
  const [didWeDoIt, setDidWeDoIt] = useState("");
  const [didItHelp, setDidItHelp] = useState("");
  const step = state?.cycle.step ?? 0;
  const body = () => ({ held_date: state?.demo_today, answer_did_we_do_it: didWeDoIt, answer_did_it_help: didItHelp, statuses: {} });

  return (
    <div className="mx-auto max-w-[980px] space-y-6">
      <StepHeader step={4} title="Check in with the team">
        Five to ten minutes. Mark each commitment, then write down the team’s two answers.
      </StepHeader>

      <Panel title="Did each commitment happen?">
        <Empty title={m("EMPTY_SCREEN_4")}>Each commitment will appear here with Done, Partly and Not done.</Empty>
      </Panel>

      <Panel title="What the team says">
        <div className="grid gap-4 md:grid-cols-2">
          <label className="t-small flex flex-col gap-1 font-semibold">
            Did we do what we said?
            <textarea value={didWeDoIt} onChange={(e) => setDidWeDoIt(e.target.value)} rows={4} className="voice p-3 text-[1.05rem] font-normal" />
          </label>
          <label className="t-small flex flex-col gap-1 font-semibold">
            Did it make a difference?
            <textarea value={didItHelp} onChange={(e) => setDidItHelp(e.target.value)} rows={4} className="voice p-3 text-[1.05rem] font-normal" />
          </label>
        </div>
        {feedback}
      </Panel>

      <Fold title="See the evidence side by side">
        <div className="grid gap-6 md:grid-cols-3">
          <div>
            <h3 className="t-small font-semibold">What we did</h3>
            <p className="t-small mt-1 text-muted">Each commitment’s status.</p>
          </div>
          <div>
            <h3 className="t-small font-semibold">What the team noticed</h3>
            <p className="t-small mt-1 text-muted">The team’s two answers.</p>
          </div>
          <div>
            <h3 className="t-small font-semibold">{state?.goal?.label ?? "Business goal"}</h3>
            <p className="t-small mt-1 text-muted">
              {state?.goal ? `${state.goal.baseline ?? "—"} before, ${m("NEXT_QUARTERLY_UPDATE").toLowerCase()}` : "Set a goal on Read results first."}
            </p>
          </div>
        </div>
        <Note>{m("EVIDENCE_NOTE")}</Note>
      </Fold>

      <Fold title="Summary for the record (AI draft)">
        <Button busy={pending === "draft_review_summary"} busyLabel="Drafting…" onClick={() => run("draft_review_summary", body())}>
          Draft review summary
        </Button>
      </Fold>

      {/* Next-step choices appear only after Confirm review (ui_reference rule 8); Demo 0 builds Keep going and New focus */}
      {step === 5 && (
        <Panel title="What next?">
          <div className="flex flex-wrap gap-3">
            <Button busy={pending === "keep_going"} onClick={() => run("keep_going")}>Keep going</Button>
            <Button busy={pending === "new_focus"} onClick={() => run("new_focus")}>New focus</Button>
          </div>
        </Panel>
      )}

      <BottomBar next="After confirming, you choose: keep going or start a new focus.">
        <Button busy={pending === "save_review_draft"} busyLabel="Saving…" onClick={() => run("save_review_draft", body())}>Save draft</Button>
        <Button primary busy={pending === "confirm_review"} busyLabel="Confirming…" onClick={() => run("confirm_review", body())}>
          Confirm review
        </Button>
      </BottomBar>
    </div>
  );
}
