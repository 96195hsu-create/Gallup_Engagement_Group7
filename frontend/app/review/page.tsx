"use client";

import { ShareLink } from "@/components/ShareLink";
import { GoalPath } from "@/components/GoalPath";
import { Feedback } from "@/components/Feedback";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ActionBar, Button, CheckIcon, DraftLabel, Empty, Note, Page, PageHeader, QPill, Ring, STATUS_TONE, Tag, TaskCard, TextLink } from "@/components/ui";
import { BarAnchor, Icon, RouteMap, type Part } from "@/components/RouteMap";
import { LockedStep, StepBanner, useStep, useUnsaved } from "@/components/flow";
import { useAction } from "@/components/useAction";
import { api, type TeamCheckView } from "@/lib/api";
import { usePresenter } from "@/lib/presenter";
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
const ANSWER_TONE: Record<string, string> = { Yes: "bg-rise-bg text-rise", Partially: "bg-fall-bg text-fall", No: "bg-flag-bg text-flag" };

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
            value === status ? STATUS_TONE[status] : "border-line bg-surface hover:bg-soft disabled:opacity-50"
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
type Choice = "keep_going" | "adjust_plan" | "new_focus";

/** The ways on after a confirmed review, chosen in the sticky bar so they are always in reach. Each says what will
 *  happen and asks once before it runs. */
function useWhatNext(cycleNumber: number, heldDate: string) {
  const router = useRouter();
  const { run, feedback, pending } = useAction();
  const [picked, setPicked] = useState<Choice | null>(null);
  // calendar-date arithmetic in UTC, so no time zone moves the day (ENV-02: no Nov 30 -> Nov 29)
  const next = (() => {
    const d = new Date(`${heldDate}T00:00:00Z`);
    d.setUTCDate(d.getUTCDate() + 30);
    return Number.isNaN(d.getTime()) ? "" : d.toISOString().slice(0, 10);
  })();
  // text: what happens, shown in the bar when the choice is confirmed
  const options: { key: Choice; title: string; text: string; yes: string; go: string }[] = [
    {
      key: "keep_going",
      title: "Keep going",
      text: `This review is saved. You go back to step 6 with the same commitments, and the next check-in is on ${next || "the held date + 30 days"}.`,
      yes: "Yes, keep going",
      go: "/track",
    },
    {
      key: "adjust_plan",
      title: "Change the plan",
      text: "This review is saved. You go back to step 2 to plan another meeting with the team. The commitments come with you: keep, change, drop or add to them in step 5.",
      yes: "Yes, change the plan",
      go: "/kit",
    },
    {
      key: "new_focus",
      title: "Finish this cycle",
      text: `Cycle ${cycleNumber} is saved in Decision history. Cycle ${cycleNumber + 1} starts at step 1 with the same goal; unfinished commitments wait there and you choose which to bring.`,
      yes: `Yes, finish cycle ${cycleNumber}`,
      go: "/results",
    },
  ];
  async function confirm(o: (typeof options)[number]) {
    const r = await run(o.key);
    if (r?.ok) router.push(o.go);
  }
  return { next, picked, setPicked, confirm, pending, feedback, chosen: options.find((o) => o.key === picked) };
}

export default function ReviewPage() {
  const { state, m, teamId } = useTeam();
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
  const answered = Boolean(didWeDoIt && didItHelp);
  const parts: Part[] = [
    { id: "part-statuses", icon: "list", title: "Statuses", state: confirmed || answered ? "done" : "now" },
    { id: "part-answers", icon: "answers", title: "Team’s answers", state: confirmed || answered ? "done" : "now" },
    { id: "part-evidence", icon: "evidence", title: "Evidence", state: confirmed || answered ? "done" : "todo" },
    { id: "part-summary", icon: "summary", title: "Summary", state: confirmed || summary.trim() ? "done" : "optional" },
    { id: "part-confirm", icon: "next", title: confirmed ? "What next ↓" : "Confirm ↓", state: confirmed ? "done" : answered ? "now" : "todo" },
  ];

  if (!flow.open) return <LockedStep screen={7} title="Check in with the team" />;
  return (
    <Page
      bar={
        choosing ? (
          <ActionBar label={choice.chosen ? choice.chosen.title : "Review confirmed"} next={choice.chosen ? choice.chosen.text : review?.suggested_next?.message ?? `Not done yet: keep going (next check-in ${choice.next || "in 30 days"}). Not working: change the plan. Done: finish this cycle.`}>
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
                {/* the code-suggested next step is the one filled button (one per screen); the others stay in reach */}
                {(["keep_going", "adjust_plan", "new_focus"] as Choice[]).map((k) => {
                  const primary = k === (review?.suggested_next?.choice ?? "new_focus");
                  return (
                    <Button key={k} variant={primary ? "primary" : "dark"} icon={primary ? "check" : undefined} onClick={() => choice.setPicked(k)}>
                      {{ keep_going: "Keep going", adjust_plan: "Change the plan", new_focus: "Finish this cycle" }[k]}
                    </Button>
                  );
                })}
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
      {/* UX review item 13: one focal point, how many commitments are done (a count of rows, not a statistic) */}
      {!!review?.commitments.length && (
        <div className="mt-4 flex flex-wrap items-center gap-4 rounded-lg border-2 border-brand bg-tint/40 px-5 py-4">
          <p className="text-[2rem] font-bold leading-none">
            {review.commitments.filter((c) => (statuses[String(c.commitment_id)] ?? c.progress) === "done").length} of {review.commitments.length}
          </p>
          <p className="font-semibold">
            commitments done
            <span className="t-small block font-normal text-muted">
              Ask the team, agree each status, then write down their two answers. <TextLink href="/summary">Cycle summary</TextLink>
            </span>
          </p>
        </div>
      )}
      <StepBanner screen={7} />
      <GoalPath goal={state?.goal?.label} items={cards} focus={review?.evidence.items} actions={review?.commitments.length ?? 0} />
      {choice.feedback}
      <RouteMap label="Parts of this check-in" parts={parts} />

      {/* the items to improve are in the goal path above (UX review item 9: say it once) */}

      <TaskCard n={1} id="part-statuses" status={confirmed || answered ? "done" : "now"} title="Record each status with the team" aside={<TextLink href="/track">Open the tracker</TextLink>}>
        <p className="t-small mb-4 text-muted">From step 6 · you record what the team says; the team check lets each person answer too</p>
        <TeamCheckBar check={review?.team_check ?? null} teamId={teamId} readOnly={confirmed} run={run} pending={pending} m={m} />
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
                  label={`Status recorded with the team for: ${c.text}`}
                  readOnly={confirmed}
                  value={statuses[String(c.commitment_id)] ?? c.progress}
                  onSelect={(s) => edit(setStatuses)({ ...statuses, [String(c.commitment_id)]: s })}
                />
                <TeamVotes
                  check={review?.team_check ?? null}
                  id={String(c.commitment_id)}
                  chosen={statuses[String(c.commitment_id)] ?? c.progress}
                  differs={m("TEAM_CHECK_DIFFERS")}
                />
              </li>
            ))}
          </ul>
        )}
      </TaskCard>

      <TaskCard n={2} id="part-answers" title="Record the team’s answers" status={confirmed || answered ? "done" : "now"}>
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

      <TaskCard n={3} id="part-evidence" title="See the evidence side by side" status={confirmed || answered ? "done" : "todo"}>
        <div className="grid gap-3 md:grid-cols-3">
          <div className="flex items-center gap-4 rounded-lg border border-line p-4">
            <Ring done={counts.filter((x) => x === "done").length} partly={counts.filter((x) => x === "in_progress").length} total={counts.length} />
            <div>
              <p className="t-small flex items-center gap-1.5 font-semibold text-muted">
                <Icon name="list" /> What we did
              </p>
              <ul className="t-small mt-1 space-y-0.5">
                {(["done", "in_progress", "not_started"] as const).map((k) => (
                  <li key={k} className="flex items-center gap-2">
                    <span className={`h-2.5 w-2.5 rounded-full ${{ done: "bg-brand", in_progress: "bg-fall-bar", not_started: "bg-chip" }[k]}`} aria-hidden />
                    {counts.filter((x) => x === k).length} {STATUS[k].toLowerCase()}
                  </li>
                ))}
              </ul>
            </div>
          </div>
          <div className="rounded-lg border border-line p-4">
            <p className="t-small flex items-center gap-1.5 font-semibold text-muted">
              <Icon name="answers" /> What the team noticed
            </p>
            <dl className="t-small mt-2 space-y-2">
              {[
                ["Did we do it?", didWeDoIt],
                ["Did it help?", didItHelp],
              ].map(([q, a]) => (
                <div key={q} className="flex items-center justify-between gap-2">
                  <dt>{q}</dt>
                  <dd className={`rounded-full px-2.5 py-0.5 font-semibold ${a ? ANSWER_TONE[a] : "border border-dashed border-line text-muted"}`}>{a || "—"}</dd>
                </div>
              ))}
            </dl>
          </div>
          <div className="rounded-lg border border-line p-4">
            <p className="t-small flex items-center gap-1.5 font-semibold text-muted">
              <Icon name="evidence" /> {kpi?.label ?? "Business goal"}
            </p>
            {kpi ? (
              <div className="mt-2 flex items-center gap-2">
                <span className="rounded-lg bg-soft px-3 py-2 text-center">
                  <span className="t-caption block text-muted">Before</span>
                  <span className="text-[1.125rem] font-semibold">{kpi.before}</span>
                </span>
                <svg aria-hidden width="18" height="14" viewBox="0 0 18 14" className="shrink-0 text-muted">
                  <path d="M1 7h14M11 3l4 4-4 4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeDasharray="3 2" strokeLinecap="round" />
                </svg>
                <span className="t-small flex-1 rounded-lg border border-dashed border-line px-3 py-2 text-muted">{kpi.next_value}</span>
              </div>
            ) : (
              <p className="t-small mt-2 text-muted">Set a goal in step 1 first.</p>
            )}
          </div>
        </div>
        <Note>{review?.evidence.note ?? m("EVIDENCE_NOTE")}</Note>
      </TaskCard>

      <TaskCard
        n={4}
        id="part-summary"
        title="Summary for the record"
        status={confirmed ? "done" : "todo"}
        aside={
          <>
            <DraftLabel />
            {!confirmed && <Feedback kind="review_draft" onBad={() => save("draft_review_summary")} badLabel="Draft again" onUndo={() => run("restore_draft", { kind: "review_draft" })} />}
            {!confirmed && <Tag>Optional</Tag>}
          </>
        }
      >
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
      </TaskCard>
      <BarAnchor id="part-confirm" />
    </Page>
  );
}

const STATUS_WORD: Record<string, string> = { done: "done", in_progress: "in progress", not_started: "not started" };

/** The team check (judges' feedback): open the anonymous link, see how many have answered, add demo answers. */
function TeamCheckBar({
  check,
  teamId,
  readOnly,
  run,
  pending,
  m,
}: {
  check: TeamCheckView | null;
  teamId: string;
  readOnly: boolean;
  run: (action: string, body?: Record<string, unknown>) => Promise<unknown>;
  pending: string | null;
  m: (key: string) => string;
}) {
  const { state } = useTeam();
  const presenter = usePresenter();
  if (readOnly && !check) return null;
  return (
    <div className="mb-4 rounded-lg border border-line bg-soft px-4 py-3">
      <p className="flex flex-wrap items-center gap-3">
        <span className="font-semibold">Team check</span>
        {!check ? (
          <Button variant="outline" busy={pending === "open_team_check"} busyLabel="Opening…" onClick={() => run("open_team_check")}>
            Open the team check
          </Button>
        ) : (
          <>
            <span className="t-small text-muted">
              {check.response_count} {check.response_count === 1 ? "answer" : "answers"}
              {check.shown ? "" : ` · counts show from ${check.min_n}`}
            </span>
            {check.open && (
              <>
                {presenter && (
<Button variant="outline" busy={pending === "add_sample_check_answers"} busyLabel="Adding…" onClick={() => run("add_sample_check_answers")}>
                  Add 5 sample answers (demo)
                </Button>
)}
              </>
            )}
          </>
        )}
      </p>
      <p className="t-caption mt-1.5 text-muted">{m("TEAM_CHECK_NOTE")}</p>
      {check?.open && !readOnly && (
        <ShareLink
          path={`/check?team=${teamId}&cycle=${state?.cycle.cycle_id ?? ""}`}
          message={(url) => `Quick check before our review: for each thing we agreed, is it done, in progress or not started? Anonymous, 1 minute. ${url}`}
        />
      )}
    </div>
  );
}

/** The team's counts beside the status the manager chose, and a flag when the team's majority differs. */
function TeamVotes({ check, id, chosen, differs }: { check: TeamCheckView | null; id: string; chosen: string; differs: string }) {
  const votes = check?.shown ? check.votes[id] : undefined;
  if (!votes) return null;
  const parts = (["done", "in_progress", "not_started"] as const).filter((s) => votes[s]).map((s) => `${votes[s]} ${STATUS_WORD[s]}`);
  const majority = check?.majority[id];
  return (
    <p className="t-small mt-2 text-muted">
      Team: {parts.join(" · ")}
      {majority && majority !== chosen && <span className="ml-2 font-semibold text-fall">{differs}</span>}
    </p>
  );
}
