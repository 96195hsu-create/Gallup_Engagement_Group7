"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { LinkedItems } from "@/components/linked";
import { ActionBar, Button, ButtonLink, CheckIcon, Empty, Fold, Note, Page, PageHeader, Panel, QPill, TaskCard, TextLink } from "@/components/ui";
import { LockedStep, StepBanner, useStep, useUnsaved } from "@/components/flow";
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

const STATUS: Record<string, string> = { not_started: "Not started", in_progress: "In progress", done: "Done" };

/** "Partially. Two of three steps done." -> ["Partially", "Two of three steps done."] */
function split(text = "") {
  const [choice, ...rest] = text.split(". ");
  return CHOICES.some((c) => c.key === choice) ? { choice, note: rest.join(". ") } : { choice: "", note: text };
}

function StatusControl({ value, onSelect, readOnly, label }: { value: string; onSelect: (s: string) => void; readOnly: boolean; label: string }) {
  return (
    <div className="mt-2 flex flex-wrap gap-2" role="radiogroup" aria-label={label}>
      {Object.entries(STATUS).map(([status, text]) => (
        <button
          key={status}
          type="button"
          role="radio"
          aria-checked={value === status}
          disabled={readOnly && value !== status}
          onClick={() => !readOnly && onSelect(status)}
          className={`press inline-flex min-h-10 items-center gap-1.5 rounded-lg border px-3 font-semibold ${readOnly ? "cursor-default" : "cursor-pointer"} ${
            value === status ? "border-brand bg-brand text-white" : "border-line bg-surface hover:bg-soft disabled:opacity-50"
          }`}
        >
          {value === status && <CheckIcon />}
          {text}
        </button>
      ))}
    </div>
  );
}

function Answer({
  question,
  choice,
  setChoice,
  note,
  setNote,
  readOnly,
}: {
  question: string;
  choice: string;
  setChoice: (c: string) => void;
  note: string;
  setNote: (n: string) => void;
  readOnly: boolean;
}) {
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
            disabled={readOnly && choice !== c.key}
            onClick={() => !readOnly && setChoice(c.key)}
            className={`press min-h-11 flex-1 rounded-lg border-2 px-3 font-semibold ${readOnly ? "cursor-default" : "cursor-pointer"} ${choice === c.key ? c.on : "border-line bg-surface hover:bg-soft disabled:opacity-50"}`}
          >
            {choice === c.key && <span aria-hidden>✓ </span>}
            {c.key}
          </button>
        ))}
      </div>
      {readOnly ? (
        note && <p className="voice text-[0.9375rem]">{note}</p>
      ) : open || note ? (
        <input
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="The team’s words (optional)"
          className="voice px-3 text-[0.9375rem]"
          aria-label={`${question} note`}
        />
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
type Choice = "keep_going" | "new_focus";

/** The ways on after a confirmed review. Each says what will happen and asks once before it runs. The sticky bar and the
 *  panel at the top share this state, so the choice can be made from either. */
function useWhatNext(cycleNumber: number, heldDate: string) {
  const router = useRouter();
  const { run, feedback, pending } = useAction();
  const [picked, setPicked] = useState<Choice | null>(null);
  const next = (() => {
    const d = new Date(`${heldDate}T00:00:00`);
    d.setDate(d.getDate() + 30);
    return Number.isNaN(d.getTime()) ? "" : d.toISOString().slice(0, 10);
  })();
  const options: { key: Choice; title: string; text: string; yes: string; go: string }[] = [
    {
      key: "new_focus",
      title: "Finish this cycle",
      text: `Close cycle ${cycleNumber} and start cycle ${cycleNumber + 1} at step 1 with the same goal. Unfinished commitments wait there; you choose which to bring.`,
      yes: `Yes, finish cycle ${cycleNumber}`,
      go: "/results",
    },
    {
      key: "keep_going",
      title: "Keep going",
      text: `The same commitments continue for another round. You go back to step 6, and the next check-in is on ${next || "the held date + 30 days"}.`,
      yes: "Yes, keep going",
      go: "/track",
    },
  ];
  async function confirm(o: (typeof options)[number]) {
    const r = await run(o.key);
    if (r?.ok) router.push(o.go);
  }
  return { options, picked, setPicked, confirm, pending, feedback, chosen: options.find((o) => o.key === picked) };
}

function WhatNext({ choice }: { choice: ReturnType<typeof useWhatNext> }) {
  const { options, picked, setPicked, confirm, pending, feedback } = choice;
  return (
    <Panel title="What next?">
      <p className="t-small -mt-1 mb-4 text-muted">The review is confirmed. Choose how this cycle ends or continues.</p>
      <div className="grid gap-3 md:grid-cols-3">
        {options.map((o) => (
          <div key={o.key} className={`flex flex-col rounded-[10px] p-4 ${picked === o.key ? "border-2 border-brand bg-tint/40" : "border border-line"}`}>
            <p className="font-semibold">{o.title}</p>
            <p className="t-small mt-1 flex-1 text-muted">{o.text}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {picked === o.key ? (
                <>
                  <Button variant="outline" busy={pending === o.key} busyLabel="Working…" onClick={() => confirm(o)}>
                    {o.yes}
                  </Button>
                  <Button variant="secondary" onClick={() => setPicked(null)}>
                    Cancel
                  </Button>
                </>
              ) : (
                <Button variant="outline" onClick={() => setPicked(o.key)}>
                  {o.title}
                </Button>
              )}
            </div>
          </div>
        ))}
        <div className="flex flex-col rounded-[10px] border border-line p-4">
          <p className="font-semibold">Change goal</p>
          <p className="t-small mt-1 flex-1 text-muted">Pick another business goal on step 1. “No, start a new cycle” closes this cycle the same way as Finish this cycle.</p>
          <div className="mt-3">
            <ButtonLink href="/results">Go to step 1</ButtonLink>
          </div>
        </div>
      </div>
      <p className="t-small mt-3 text-muted">
        Adjust the plan (change the commitments and review again) <span className="t-caption rounded-full bg-chip px-2">Soon</span>
      </p>
      {feedback}
    </Panel>
  );
}

export default function ReviewPage() {
  const { state, m } = useTeam();
  const results = useData(api.results);
  const review = useData(api.review);
  const { run, feedback, pending } = useAction();
  const [didWeDoIt, setDidWeDoIt] = useState("");
  const [didItHelp, setDidItHelp] = useState("");
  const [doNote, setDoNote] = useState("");
  const [helpNote, setHelpNote] = useState("");
  const [summary, setSummary] = useState("");
  const [statuses, setStatuses] = useState<Record<string, string>>({});
  // Unsaved edits win over the saved draft; a successful save, summary or confirm loads the server copy again.
  const [dirty, setDirty] = useState(false);
  const flow = useStep(7);
  useUnsaved(dirty && !review?.confirmed);
  // Cancel on an edit drops what was typed: the confirmed review shows again
  useEffect(() => {
    if (!flow.readOnly) return;
    const id = requestAnimationFrame(() => setDirty(false));
    return () => cancelAnimationFrame(id);
  }, [flow.readOnly]);
  const edit =
    <T,>(set: (v: T) => void) =>
    (v: T) => {
      setDirty(true);
      set(v);
    };
  useEffect(() => {
    if (!review || dirty) return;
    const id = requestAnimationFrame(() => {
      const d = review.draft;
      const a = split(d?.answer_did_we_do_it ?? "");
      const b = split(d?.answer_did_it_help ?? "");
      setDidWeDoIt(a.choice);
      setDoNote(a.note);
      setDidItHelp(b.choice);
      setHelpNote(b.note);
      setSummary(d?.summary_text ?? "");
      // SPEC 5.2: statuses start from the tracker's progress; the team changes them only if it disagrees
      setStatuses({ ...Object.fromEntries(review.commitments.map((c) => [String(c.commitment_id), c.progress])), ...(d?.statuses ?? {}) });
    });
    return () => cancelAnimationFrame(id);
  }, [review, dirty]);

  const answer = (choice: string, note: string) => (choice && note.trim() ? `${choice}. ${note.trim()}` : choice);
  const step = state?.cycle.step ?? 0;
  const confirmed = Boolean(review?.confirmed);
  const cards = step >= 1 ? (results?.cards ?? []) : [];
  const body = () => ({
    held_date: review?.draft?.held_date ?? state?.demo_today,
    answer_did_we_do_it: answer(didWeDoIt, doNote),
    answer_did_it_help: answer(didItHelp, helpNote),
    statuses,
    summary_text: summary,
  });
  const save = async (action: string) => {
    const r = await run(action, body());
    if (r?.ok) setDirty(false);
  };
  const kpi = review?.evidence.kpi;
  const counts = Object.values(statuses);
  const choice = useWhatNext(state?.cycle.cycle_number ?? 1, review?.draft?.held_date ?? state?.demo_today ?? "");
  const choosing = confirmed && flow.stage === 6;

  if (!flow.open) return <LockedStep screen={7} title="Check in with the team" />;
  return (
    <Page
      bar={
        choosing ? (
          <ActionBar label={choice.chosen ? choice.chosen.title : "Review confirmed"} next={choice.chosen ? choice.chosen.text : "Finish this cycle, or keep going for another round."}>
            {choice.chosen ? (
              <>
                <Button variant="dark" onClick={() => choice.setPicked(null)}>
                  Cancel
                </Button>
                <Button variant="primary" icon="check" busy={choice.pending === choice.chosen.key} busyLabel="Working…" onClick={() => choice.chosen && choice.confirm(choice.chosen)}>
                  {choice.chosen.yes}
                </Button>
              </>
            ) : (
              <>
                <Button variant="dark" onClick={() => choice.setPicked("keep_going")}>
                  Keep going
                </Button>
                <Button variant="primary" icon="check" onClick={() => choice.setPicked("new_focus")}>
                  Finish this cycle
                </Button>
              </>
            )}
          </ActionBar>
        ) : (
          <ActionBar next="Then finish this cycle, or keep going for another round">
            <Button variant="dark" busy={pending === "save_review_draft"} busyLabel="Saving…" onClick={() => save("save_review_draft")}>
              Save draft
            </Button>
            <Button variant="primary" icon="check" busy={pending === "confirm_review"} busyLabel="Confirming…" onClick={() => save("confirm_review")}>
              Confirm review
            </Button>
          </ActionBar>
        )
      }
    >
      <PageHeader step={7} title="Check in with the team" />
      <StepBanner screen={7} />

      {/* SPEC 5.2 / 6.6: after Confirm review, the cycle's next step is chosen here (ui_reference rule 8) */}
      {choosing && <WhatNext choice={choice} />}

      {cards.length > 0 && (
        <LinkedItems
          cards={cards}
          focus={review?.evidence.items ?? []}
          note={review?.evidence.items.length ? "Focus items chosen in the meeting." : "Focus items are marked once the meeting record is confirmed."}
        />
      )}

      <TaskCard n={1} title="Confirm the statuses with the team" aside={<TextLink href="/track">Open the tracker</TextLink>}>
        <p className="t-small mb-4 text-muted">From step 6 · change only if the team disagrees</p>
        {!review?.commitments.length ? (
          <Empty title={m("EMPTY_STEP_7")} />
        ) : (
          <ul className="space-y-3">
            {review.commitments.map((c) => (
              <li key={c.commitment_id} className="rounded-lg border border-line p-3">
                <p className="flex flex-wrap items-center gap-2">
                  <QPill id={c.item_id} size="sm" />
                  <span className="font-semibold">{c.text}</span>
                </p>
                <StatusControl
                  label={`Team-confirmed status of: ${c.text}`}
                  readOnly={confirmed}
                  value={statuses[String(c.commitment_id)] ?? c.progress}
                  onSelect={(s) => edit(setStatuses)({ ...statuses, [String(c.commitment_id)]: s })}
                />
              </li>
            ))}
          </ul>
        )}
      </TaskCard>

      <TaskCard n={2} title="Record the team’s answers" status={confirmed ? "done" : "now"}>
        <div className="grid gap-6 md:grid-cols-2">
          <Answer
            question="Did we do what we said?"
            readOnly={confirmed}
            choice={didWeDoIt}
            setChoice={edit(setDidWeDoIt)}
            note={doNote}
            setNote={edit(setDoNote)}
          />
          <Answer
            question="Did it make a difference?"
            readOnly={confirmed}
            choice={didItHelp}
            setChoice={edit(setDidItHelp)}
            note={helpNote}
            setNote={edit(setHelpNote)}
          />
        </div>
        <Note>
          {confirmed
            ? "Confirmed review · read-only."
            : "Source: the team’s answers at this check-in. Click one for each question; a note is optional. Save draft keeps them for your next visit."}
        </Note>
        {feedback}
      </TaskCard>

      <Fold title="See the evidence side by side">
        <div className="grid gap-6 md:grid-cols-3">
          <div>
            <h3 className="font-semibold">What we did</h3>
            <p className="t-small mt-1 text-muted">
              {counts.length
                ? `${counts.filter((s) => s === "done").length} done · ${counts.filter((s) => s === "in_progress").length} in progress · ${counts.filter((s) => s === "not_started").length} not started`
                : "Each commitment’s status."}
            </p>
          </div>
          <div>
            <h3 className="font-semibold">What the team noticed</h3>
            <p className="t-small mt-1 text-muted">
              {didWeDoIt || didItHelp ? `Did we do it: ${didWeDoIt || "—"} · Did it help: ${didItHelp || "—"}` : "The team’s two answers."}
            </p>
          </div>
          <div>
            <h3 className="font-semibold">{kpi?.label ?? "Business goal"}</h3>
            <p className="t-small mt-1 text-muted">{kpi ? `${kpi.before} before · ${kpi.next_value}` : "Set a goal in step 1 first."}</p>
          </div>
        </div>
        <Note>{review?.evidence.note ?? m("EVIDENCE_NOTE")}</Note>
      </Fold>

      <Fold title="Summary for the record (AI draft)">
        {!confirmed && (
          <Button variant="outline" busy={pending === "draft_review_summary"} busyLabel="Drafting…" onClick={() => save("draft_review_summary")}>
            Draft review summary
          </Button>
        )}
        <textarea
          className="voice mt-3 w-full p-3"
          rows={5}
          value={summary}
          readOnly={confirmed}
          onChange={(e) => edit(setSummary)(e.target.value)}
          placeholder="Write the summary, or draft one from the statuses and answers, then edit it"
          aria-label="Review summary"
        />
      </Fold>

    </Page>
  );
}
