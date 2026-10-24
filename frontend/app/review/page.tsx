"use client";

import { useState } from "react";
import { LinkedItems } from "@/components/linked";
import { ActionBar, Button, Empty, Fold, Note, Page, PageHeader, Panel, TaskCard, TextLink } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

// The team's two answers are one click each (instructor feedback 2026-10-21); a note in the team's own words is optional.
// Saved as text, e.g. "Partially" or "Partially. Two of three steps done.", so the Review record is unchanged.
const CHOICES = [
  { key: "Yes", on: "border-rise-bar bg-rise-bg text-rise" },
  { key: "Partially", on: "border-fall-bar bg-fall-bg text-fall" },
  { key: "No", on: "border-flag-bar bg-flag-bg text-flag" },
];

function Answer({ question, choice, setChoice, note, setNote }: { question: string; choice: string; setChoice: (c: string) => void; note: string; setNote: (n: string) => void }) {
  const [open, setOpen] = useState(false);
  return (
    <fieldset className="flex flex-col gap-2.5">
      <legend className="mb-2.5 font-semibold">{question}</legend>
      <div className="flex gap-2" role="radiogroup" aria-label={question}>
        {CHOICES.map((c) => (
          <button
            key={c.key}
            type="button"
            role="radio"
            aria-checked={choice === c.key}
            onClick={() => setChoice(c.key)}
            className={`press min-h-11 flex-1 cursor-pointer rounded-lg border-2 px-3 font-semibold ${choice === c.key ? c.on : "border-line bg-surface hover:bg-soft"}`}
          >
            {choice === c.key && <span aria-hidden>✓ </span>}
            {c.key}
          </button>
        ))}
      </div>
      {open || note ? (
        <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="The team’s words (optional)" className="voice px-3 text-[0.9375rem]" aria-label={`${question} note`} />
      ) : (
        <button type="button" onClick={() => setOpen(true)} className="t-small w-fit cursor-pointer text-action hover:underline">
          + Add a note
        </button>
      )}
    </fieldset>
  );
}

/** Step 7 of 7 (SPEC steps 4 and 5): confirm statuses, the team's two answers, evidence side by side.
 *  It does not repeat the tracker (ui_reference M) and never presents evidence as cause. */
export default function ReviewPage() {
  const { state, m } = useTeam();
  const results = useData(api.results);
  const { run, feedback, pending } = useAction();
  const [didWeDoIt, setDidWeDoIt] = useState("");
  const [didItHelp, setDidItHelp] = useState("");
  const [doNote, setDoNote] = useState("");
  const [helpNote, setHelpNote] = useState("");
  const answer = (choice: string, note: string) => (choice && note.trim() ? `${choice}. ${note.trim()}` : choice);
  const step = state?.cycle.step ?? 0;
  const cards = step >= 1 ? results?.cards ?? [] : [];
  const body = () => ({ held_date: state?.demo_today, answer_did_we_do_it: answer(didWeDoIt, doNote), answer_did_it_help: answer(didItHelp, helpNote), statuses: {} });

  return (
    <Page
      bar={
        <ActionBar next="Then choose: keep going, adjust the plan, or a new focus">
          <Button variant="dark" busy={pending === "save_review_draft"} busyLabel="Saving…" onClick={() => run("save_review_draft", body())}>
            Save draft
          </Button>
          <Button variant="primary" icon="check" busy={pending === "confirm_review"} busyLabel="Confirming…" onClick={() => run("confirm_review", body())}>
            Confirm review
          </Button>
        </ActionBar>
      }
    >
      <PageHeader step={7} title="Check in with the team" />

      {cards.length > 0 && <LinkedItems cards={cards} note="Focus items are marked once the meeting record is confirmed." />}

      <TaskCard n={1} title="Confirm the statuses with the team" aside={<TextLink href="/track">Open the tracker</TextLink>}>
        <p className="t-small mb-4 text-muted">From step 6 · change only if the team disagrees</p>
        <Empty title={m("EMPTY_STEP_7")} />
      </TaskCard>

      <TaskCard n={2} title="Record the team’s answers" status={step === 4 ? "now" : "todo"}>
        <div className="grid gap-6 md:grid-cols-2">
          <Answer question="Did we do what we said?" choice={didWeDoIt} setChoice={setDidWeDoIt} note={doNote} setNote={setDoNote} />
          <Answer question="Did it make a difference?" choice={didItHelp} setChoice={setDidItHelp} note={helpNote} setNote={setHelpNote} />
        </div>
        <Note>Source: the team’s answers at this check-in. Click one for each question; a note is optional.</Note>
        {feedback}
      </TaskCard>

      <Fold title="See the evidence side by side">
        <div className="grid gap-6 md:grid-cols-3">
          <div>
            <h3 className="font-semibold">What we did</h3>
            <p className="t-small mt-1 text-muted">Each commitment’s status.</p>
          </div>
          <div>
            <h3 className="font-semibold">What the team noticed</h3>
            <p className="t-small mt-1 text-muted">The team’s two answers.</p>
          </div>
          <div>
            <h3 className="font-semibold">{state?.goal?.label ?? "Business goal"}</h3>
            <p className="t-small mt-1 text-muted">
              {state?.goal ? `${state.goal.baseline ?? "—"} before · ${state.next_value ?? ""}` : "Set a goal in step 1 first."}
            </p>
          </div>
        </div>
        <Note>{m("EVIDENCE_NOTE")}</Note>
      </Fold>

      <Fold title="Summary for the record (AI draft)">
        <Button variant="outline" busy={pending === "draft_review_summary"} busyLabel="Drafting…" onClick={() => run("draft_review_summary", body())}>
          Draft review summary
        </Button>
      </Fold>

      {/* Next-step choices appear only after Confirm review (ui_reference rule 8); Demo 0 builds Keep going and New focus */}
      {step === 5 && (
        <Panel title="What next?">
          <div className="flex flex-wrap gap-3">
            <Button busy={pending === "keep_going"} onClick={() => run("keep_going")}>
              Keep going
            </Button>
            <Button busy={pending === "new_focus"} onClick={() => run("new_focus")}>
              New focus
            </Button>
            <TextLink href="/results">Change goal</TextLink>
            <span className="t-small inline-flex items-center gap-2 rounded-lg border border-dashed border-line px-3 text-muted" aria-disabled>
              Adjust the plan <span className="t-caption rounded-full bg-chip px-2">Soon</span>
            </span>
          </div>
        </Panel>
      )}
    </Page>
  );
}
