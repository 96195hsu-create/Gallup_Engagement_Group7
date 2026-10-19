"use client";

import { useState } from "react";
import { LinkedItems } from "@/components/linked";
import { ActionBar, Button, Empty, Fold, Note, Page, PageHeader, Panel, TaskCard, TextLink } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Rating = "good" | "fair" | "poor";
const RATING: Record<Rating, { label: string; on: string; dot: string }> = {
  good: { label: "Good", on: "border-brand bg-rise-bg text-rise", dot: "var(--brand)" },
  fair: { label: "Fair", on: "border-fall-bar bg-fall-bg text-fall", dot: "var(--fall-bar)" },
  poor: { label: "Poor", on: "border-flag-bar bg-flag-bg text-flag", dot: "var(--flag-bar)" },
};

/** The team's own Good / Fair / Poor answer (ui_reference P). A dot and the word, so colour is never the only signal. */
function RatingGroup({ question, value, onChange }: { question: string; value: Rating | null; onChange: (r: Rating) => void }) {
  return (
    <div role="radiogroup" aria-label={`${question} The team's rating`} className="grid grid-cols-3 gap-2">
      {(Object.keys(RATING) as Rating[]).map((r) => (
        <button
          key={r}
          type="button"
          role="radio"
          aria-checked={value === r}
          onClick={() => onChange(r)}
          className={`press flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-lg border-2 text-[1.0625rem] font-semibold ${
            value === r ? RATING[r].on : "border-line bg-surface text-ink hover:bg-soft"
          }`}
        >
          <span className="h-2.5 w-2.5 rounded-full" style={{ background: RATING[r].dot }} aria-hidden />
          {RATING[r].label}
        </button>
      ))}
    </div>
  );
}

function RatingChip({ label, value }: { label: string; value: Rating | null }) {
  if (!value) return null;
  return (
    <span className={`t-small inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-semibold ${RATING[value].on}`}>
      <span className="h-2 w-2 rounded-full" style={{ background: RATING[value].dot }} aria-hidden />
      {label}: {RATING[value].label}
    </span>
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
  const [ratingDid, setRatingDid] = useState<Rating | null>(null);
  const [ratingHelp, setRatingHelp] = useState<Rating | null>(null);
  const step = state?.cycle.step ?? 0;
  const cards = step >= 1 ? results?.cards ?? [] : [];
  const body = () => ({
    held_date: state?.demo_today,
    answer_did_we_do_it: didWeDoIt,
    answer_did_it_help: didItHelp,
    rating_did_we_do_it: ratingDid,
    rating_did_it_help: ratingHelp,
    statuses: {},
  });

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

      {cards.length > 0 && <LinkedItems cards={cards} note="The item the team chose is recorded with the meeting." />}

      <TaskCard n={1} title="Confirm the statuses with the team" aside={<TextLink href="/track">Open the tracker</TextLink>}>
        <p className="t-small mb-4 text-muted">Filled in from step 6. Change one only if the team sees it differently.</p>
        <Empty title={m("EMPTY_SCREEN_4")}>Each commitment appears here with its tracked status and a “Team confirms” choice: Done, Partly or Not done.</Empty>
      </TaskCard>

      <TaskCard n={2} title="Write down the team’s answers" status={step === 4 ? "now" : "todo"}>
        <div className="grid gap-6 md:grid-cols-2">
          {(
            [
              ["Did we do what we said?", ratingDid, setRatingDid, didWeDoIt, setDidWeDoIt],
              ["Did it make a difference?", ratingHelp, setRatingHelp, didItHelp, setDidItHelp],
            ] as const
          ).map(([question, rating, setRating, text, setText]) => (
            <div key={question} className="flex flex-col gap-2">
              <h3 className="text-[1.0625rem] font-semibold">{question}</h3>
              <RatingGroup question={question} value={rating} onChange={setRating} />
              <label className="t-small mt-1 flex flex-col gap-1.5 text-muted">
                In the team’s words
                <textarea value={text} onChange={(e) => setText(e.target.value)} rows={4} className="voice p-3.5 text-[1.0625rem] text-ink" />
              </label>
            </div>
          ))}
        </div>
        <Note>
          Pick the team’s answer: Good, Fair or Poor, then add their words. This is the team’s own view, not a score of the action, and it is never added
          up into one.
        </Note>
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
            {(ratingDid || ratingHelp) && (
              <p className="mt-2 flex flex-wrap gap-1.5">
                <RatingChip label="Did it" value={ratingDid} />
                <RatingChip label="Difference" value={ratingHelp} />
              </p>
            )}
          </div>
          <div>
            <h3 className="font-semibold">{state?.goal?.label ?? "Business goal"}</h3>
            <p className="t-small mt-1 text-muted">
              {state?.goal ? `${state.goal.baseline ?? "—"} before, ${m("NEXT_QUARTERLY_UPDATE").toLowerCase()}` : "Set a goal in step 1 first."}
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
          </div>
        </Panel>
      )}
    </Page>
  );
}
