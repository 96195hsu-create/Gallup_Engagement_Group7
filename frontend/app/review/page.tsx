"use client";

import { ShareLink } from "@/components/ShareLink";
import { CheckinCard } from "@/components/Checkin";
import { LinkedItems } from "@/components/linked";
import { Feedback } from "@/components/Feedback";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ActionBar, Button, DraftLabel, Empty, InfoTip, Page, PageHeader, QPill, CheckIcon, Ring, STATUS_NAME, StatusStepper, Tag, TaskCard, TextLink } from "@/components/ui";
import { BarAnchor, Icon } from "@/components/RouteMap";
import { TeamScore } from "@/components/TeamScore";
import { readAnswer } from "@/lib/answers";
import { LockedStep, StepBanner, useStep, useUnsaved } from "@/components/flow";
import { useAction } from "@/components/useAction";
import { api, type TeamCheckView } from "@/lib/api";
import { usePresenter } from "@/lib/presenter";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";
import { useItemRoles } from "@/lib/roles";

const SCALE = ["1", "2", "3", "4", "5"];

/** One of the team's two answers, 1 to 5 (user 2026-11-30, OPEN_ITEMS #109). The survey's mean once 4 people answered;
 *  until then what the team says in the meeting, one click. A note in the team's own words is optional. */
function Answer({ question, score, n, choice, setChoice, note, setNote, readOnly, recorded }: { question: string; score?: string; n?: number; choice: string; setChoice: (c: string) => void; note: string; setNote: (n: string) => void; readOnly: boolean; recorded?: string }) {
  const [open, setOpen] = useState(false);
  return (
    <fieldset className="flex flex-col gap-2.5">
      <legend className="mb-2.5 font-semibold">{question}</legend>
      {readOnly ? (
        <TeamScore text={recorded} large />
      ) : score ? (
        <div className="flex flex-wrap items-center gap-3">
          <TeamScore text={`${score} of 5`} large />
          <span className="rounded-full bg-tint px-3 py-0.5 font-semibold text-action">{n} answers</span>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-5 gap-2" role="radiogroup" aria-label={question}>
            {SCALE.map((c) => (
              <button
                key={c}
                type="button"
                role="radio"
                aria-checked={choice === c}
                onClick={() => setChoice(c)}
                className={`press min-h-11 cursor-pointer rounded-lg border-2 text-[1.125rem] font-bold ${choice === c ? "border-brand bg-tint text-action" : "border-line bg-surface hover:bg-soft"}`}
              >
                {c}
              </button>
            ))}
          </div>
          <p className="t-small flex justify-between">
            <span>Strongly disagree</span>
            <span>Strongly agree</span>
          </p>
        </>
      )}
      {readOnly ? (
        note && <p className="voice">{note}</p>
      ) : open || note ? (
        <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="The team’s words (optional)" className="voice px-3" aria-label={`${question} note`} />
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
function useWhatNext(cycleId: number | undefined, cycleNumber: number, heldDate: string) {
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
      text: `This review is saved. You go back to Track actions with the same commitments, and the next check-in is on ${next || "the held date + 30 days"}.`,
      yes: "Yes, keep going",
      go: "/track",
    },
    {
      key: "adjust_plan",
      title: "Change the plan",
      text: "This review is saved. You go back to Plan the meeting for another meeting with the team. The commitments come with you: keep, change, drop or add to them in Record what was agreed.",
      yes: "Yes, change the plan",
      go: "/kit",
    },
    {
      key: "new_focus",
      title: "Finish this cycle",
      text: `Cycle ${cycleNumber} is saved in Decision history. Cycle ${cycleNumber + 1} starts at Read the results with the same goal; unfinished commitments wait there and you choose which to bring.`,
      yes: `Yes, finish cycle ${cycleNumber}`,
      go: `/done?cycle=${cycleId ?? ""}`,
    },
  ];
  async function confirm(o: (typeof options)[number]) {
    const r = await run(o.key);
    if (r?.ok) router.push(o.go);
  }
  return { next, picked, setPicked, confirm, pending, feedback, chosen: options.find((o) => o.key === picked) };
}

export default function ReviewPage() {
  const roles = useItemRoles();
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
  const [agreed, setAgreed] = useState<string[]>([]); // what the team agreed on in the meeting (#108)
  const [asking, setAsking] = useState(false);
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
      const one = readAnswer(d?.answer_did_we_do_it), two = readAnswer(d?.answer_did_it_help);
      setDidWeDoIt(SCALE.includes(one.score) ? one.score : "");
      setDoNote(one.note);
      setDidItHelp(SCALE.includes(two.score) ? two.score : "");
      setHelpNote(two.note);
      setSummary(d?.summary_text ?? "");
      setAgreed(d?.agreed ?? []);
      // SPEC 5.2: statuses start from the tracker's progress; the team changes them only if it disagrees
      setStatuses({ ...Object.fromEntries(review.commitments.map((c) => [String(c.commitment_id), c.progress])), ...(d?.statuses ?? {}) });
    });
    return () => cancelAnimationFrame(id);
  }, [review, dirty]);

  const scores = review?.team_check?.shown ? review.team_check.scores : undefined; // the survey's means, once they may show
  const answer = (choice: string, note: string) => (choice && note.trim() ? `${choice} of 5. ${note.trim()}` : choice ? `${choice} of 5` : scores ? note.trim() : "");
  const step = state?.cycle.step ?? 0;
  const confirmed = Boolean(review?.confirmed);
  const cards = step >= 1 ? (results?.cards ?? []) : [];
  const body = () => ({
    held_date: review?.draft?.held_date ?? state?.demo_today,
    answer_did_we_do_it: answer(didWeDoIt, doNote),
    answer_did_it_help: answer(didItHelp, helpNote),
    statuses,
    agreed,
    summary_text: summary,
  });
  // a status changed after "We agree" is not agreed any more
  const setStatus = (id: string, st: string) => {
    edit(setStatuses)({ ...statuses, [id]: st });
    setAgreed(agreed.filter((i) => i !== id));
  };
  const save = async (action: string) => {
    const r = await run(action, body());
    if (r?.ok) setDirty(false);
  };
  const kpi = review?.evidence.kpi;
  const counts = Object.values(statuses);
  const choice = useWhatNext(state?.cycle.cycle_id, state?.cycle.cycle_number ?? 1, review?.draft?.held_date ?? state?.demo_today ?? "");
  const choosing = confirmed && flow.stage === 6;
  const answered = Boolean(scores || (didWeDoIt && didItHelp));
  const ids = (review?.commitments ?? []).map((c) => String(c.commitment_id));
  const open = ids.filter((i) => !agreed.includes(i)).length;
  const mixedItems = new Set((review?.commitments ?? []).map((c) => c.item_id)).size > 1;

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
        ) : asking ? (
          <ActionBar label={`${open} of ${ids.length} not agreed yet`} next="Talk them through with the team, or confirm with your own view">
            <Button variant="dark" busy={pending === "confirm_review"} busyLabel="Confirming…" onClick={() => save("confirm_review").then(() => setAsking(false))}>
              Confirm with my view
            </Button>
            <Button variant="primary" onClick={() => { setAsking(false); document.getElementById("part-statuses")?.scrollIntoView({ behavior: "smooth", block: "start" }); }}>
              Back to the list
            </Button>
          </ActionBar>
        ) : (
          <ActionBar next="Then finish this cycle, or keep going for another round">
            <Button variant="dark" busy={pending === "save_review_draft"} busyLabel="Saving…" onClick={() => save("save_review_draft")}>
              Save draft
            </Button>
            <Button variant="primary" icon="check" busy={pending === "confirm_review"} busyLabel="Confirming…" onClick={() => (open && answered ? setAsking(true) : save("confirm_review"))}>
              Confirm review
            </Button>
          </ActionBar>
        )
      }
    >
      <PageHeader step={7} title="Check in with the team" />
      <StepBanner screen={7} />
      {choice.feedback}

      {cards.length > 0 && (
        <LinkedItems
          cards={cards}
          focus={review?.evidence.items ?? []}
          note={review?.evidence.items.length ? "Focus items chosen in the meeting." : "Focus items are marked once the meeting record is confirmed."}
        />
      )}

      <CheckinCard n={1} readOnly={confirmed} />

      <TaskCard n={2} id="part-statuses" status={confirmed || (ids.length > 0 && !open) ? "done" : "now"} title="Agree where each one stands" aside={
          <span className="flex items-center gap-3">
            {ids.length > 0 && (
              <span className={`rounded-full px-3 py-1 font-semibold ${open ? "bg-chip" : "bg-tint text-action"}`}>
                {ids.length - open} of {ids.length} agreed
              </span>
            )}
            {!mixedItems && review?.commitments[0] && <QPill id={review.commitments[0].item_id} role={roles[review.commitments[0].item_id]} size="sm" />}
            <TextLink href="/track">Open the tracker</TextLink>
          </span>
        }>
        {!review?.commitments.length ? (
          <Empty title={m("EMPTY_STEP_7")} />
        ) : (
          <ul className="divide-y divide-line overflow-hidden rounded-lg border border-line">
            {review.commitments.map((c) => (
              <li key={c.commitment_id} className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
                {mixedItems && <QPill id={c.item_id} role={roles[c.item_id]} size="sm" />}
                <span className="min-w-0 flex-1">
                  <span
                    title={[c.text, c.done_when && `Done when: ${c.done_when}`].filter(Boolean).join("\n")}
                    className="block truncate text-[1.0625rem] font-semibold"
                  >
                    {c.name || c.text}
                  </span>
                </span>
                <StatusStepper
                  label={`Status recorded with the team for: ${c.name || c.text}`}
                  readOnly={confirmed}
                  value={statuses[String(c.commitment_id)] ?? c.progress}
                  onSelect={(s) => setStatus(String(c.commitment_id), s)}
                />
                <button
                  type="button"
                  aria-pressed={agreed.includes(String(c.commitment_id))}
                  disabled={confirmed}
                  onClick={() => edit(setAgreed)(agreed.includes(String(c.commitment_id)) ? agreed.filter((i) => i !== String(c.commitment_id)) : [...agreed, String(c.commitment_id)])}
                  className={`press inline-flex min-h-10 w-40 items-center justify-center gap-2 rounded-full border-2 px-3 font-semibold ${confirmed ? "cursor-default" : "cursor-pointer"} ${agreed.includes(String(c.commitment_id)) ? "border-brand bg-brand text-white" : "border-line bg-surface hover:bg-soft"}`}
                >
                  {agreed.includes(String(c.commitment_id)) ? <><CheckIcon /> Agreed</> : confirmed ? "Manager’s view" : "We agree"}
                </button>
              </li>
            ))}
          </ul>
        )}
      </TaskCard>

      <TaskCard
        n={3}
        id="part-answers"
        title="Ask the team, 1 to 5"
        status={confirmed || answered ? "done" : "todo"}
        aside={<InfoTip text={confirmed ? "Confirmed review · read-only." : "After the meeting. The average shows from 4 answers on; with fewer, choose what the team said in the meeting."} />}
      >
        <TeamCheckBar check={review?.team_check ?? null} teamId={teamId} readOnly={confirmed} run={run} pending={pending} m={m} />
        <div className="mt-5 grid gap-6 md:grid-cols-2">
          <Answer
            question="We did what we said we would do."
            score={scores?.did_we_do_it?.mean}
            n={scores?.did_we_do_it?.n}
            recorded={review?.draft?.answer_did_we_do_it}
            readOnly={confirmed}
            choice={didWeDoIt}
            setChoice={edit(setDidWeDoIt)}
            note={doNote}
            setNote={edit(setDoNote)}
          />
          <Answer
            question="It made a difference."
            score={scores?.did_it_help?.mean}
            n={scores?.did_it_help?.n}
            recorded={review?.draft?.answer_did_it_help}
            readOnly={confirmed}
            choice={didItHelp}
            setChoice={edit(setDidItHelp)}
            note={helpNote}
            setNote={edit(setHelpNote)}
          />
        </div>
        {feedback}
      </TaskCard>

      <TaskCard
        n={4}
        id="part-evidence"
        title="See the evidence side by side"
        status={confirmed || answered ? "done" : "todo"}
        aside={<InfoTip text={review?.evidence.note ?? m("EVIDENCE_NOTE")} />}
      >
        {/* three boxes, one look: a plain label, one big fact, coloured chips (user 2026-11-23: less grey) */}
        <div className="grid gap-3 md:grid-cols-3">
          <div className="rounded-lg border border-line p-4">
            <p className="flex items-center gap-1.5 font-semibold">
              <Icon name="list" /> What we did
            </p>
            <div className="mt-2 flex items-center gap-3">
              <Ring done={counts.filter((x) => x === "done").length} partly={counts.filter((x) => x === "in_progress").length} total={counts.length} size={48} />
              <span className="t-section">
                {counts.filter((x) => x === "done").length} of {counts.length} done
              </span>
            </div>
            <p className="mt-2 flex flex-wrap gap-1.5">
              {(["in_progress", "not_started"] as const)
                .filter((k) => counts.some((x) => x === k))
                .map((k) => (
                  <span key={k} className={`t-small rounded-full px-2.5 py-0.5 font-semibold ${k === "in_progress" ? "bg-fall-bg text-fall" : "bg-chip text-ink"}`}>
                    {counts.filter((x) => x === k).length} {STATUS_NAME[k].toLowerCase()}
                  </span>
                ))}
            </p>
          </div>
          <div className="rounded-lg border border-line p-4">
            <p className="flex items-center gap-1.5 font-semibold">
              <Icon name="answers" /> What the team said
            </p>
            <dl className="mt-3 space-y-2.5">
              {[
                ["Did we do it?", confirmed ? review?.draft?.answer_did_we_do_it : scores ? `${scores.did_we_do_it.mean} of 5` : answer(didWeDoIt, "")],
                ["Did it help?", confirmed ? review?.draft?.answer_did_it_help : scores ? `${scores.did_it_help.mean} of 5` : answer(didItHelp, "")],
              ].map(([q, a]) => (
                <div key={q} className="flex items-center justify-between gap-2">
                  <dt>{q}</dt>
                  <dd>{a ? <TeamScore text={a} /> : <span className="rounded-full bg-fall-bg px-3 py-0.5 font-semibold text-fall">Not answered</span>}</dd>
                </div>
              ))}
            </dl>
          </div>
          <div className="rounded-lg border border-line p-4">
            <p className="flex items-center gap-1.5 font-semibold">
              <Icon name="evidence" /> {kpi?.label ?? "Business goal"}
            </p>
            {kpi ? (
              <>
                <p className="mt-2 flex flex-wrap items-baseline gap-x-2">
                  <span className="t-section">{kpi.before}</span>
                  <span>{kpi.year ? `in ${kpi.year}` : ""}</span>
                  {kpi.better && <span className="t-small font-semibold">· {kpi.better} is better</span>}
                </p>
                {(kpi.history?.length ?? 0) > 1 && <Trend points={kpi.history ?? []} />}
                <p className="mt-2">
                  <span className="t-small inline-block rounded-full bg-soft px-2.5 py-0.5 font-semibold">
                    Updates once a year · next: {kpi.next_value.replace(/^next value:\s*/i, "").replace(/\s*survey$/i, "")}
                  </span>
                </p>
              </>
            ) : (
              <p className="mt-2">Set a goal in Read the results first.</p>
            )}
          </div>
        </div>
      </TaskCard>

      <TaskCard
        n={5}
        id="part-summary"
        title="Summary for the record"
        status={confirmed ? "done" : "todo"}
        aside={
          <>
            {summary.trim() && <DraftLabel />}
            {!confirmed && summary.trim() && <Feedback kind="review_draft" onBad={() => save("draft_review_summary")} badLabel="Draft again" onUndo={() => run("restore_draft", { kind: "review_draft" })} />}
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
                data-gramm="false"
                data-gramm_editor="false"
                data-enable-grammarly="false"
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
  const [sharing, setSharing] = useState(false);
  const [closing, setClosing] = useState(false);
  if (readOnly && !check) return null;
  return (
    <div className="rounded-lg border border-line px-4 py-3">
      <div className="flex flex-wrap items-center gap-3">
        <span className="min-w-[14rem] flex-1">
          <span className="block font-semibold">Send the two questions to the team</span>
          {check?.open && check.response_count > 0 && !check.shown ? <span className="block">The average shows from {check.min_n} answers.</span> : !check?.shown && !check?.closed_on && <span className="block">Anonymous, 1 minute, after your meeting.</span>}
        </span>
        {!check ? (
          <Button variant="outline" busy={pending === "open_team_check"} busyLabel="Opening…" onClick={() => run("open_team_check")}>
            Open the survey
          </Button>
        ) : (
          <>
            <span className={`rounded-full px-3 py-1 font-semibold ${check.shown ? "bg-tint text-action" : "bg-soft"}`}>
              {check.open ? `${check.response_count} answered` : check.shown ? `✓ Closed · ${check.response_count} answers` : `Closed · ${check.response_count} answers, ${check.min_n} needed for an average`}
            </span>
            {check.open && !readOnly && (
              <Button variant="outline" onClick={() => setSharing(!sharing)}>
                {sharing ? "Hide the link" : "Send the link"}
              </Button>
            )}
            {check.open && !readOnly && check.response_count > 0 && !closing && (
              <Button variant="outline" onClick={() => setClosing(true)}>
                Close the survey
              </Button>
            )}
          </>
        )}
        <InfoTip text={m("TEAM_CHECK_NOTE")} />
      </div>
      {check?.open && closing && !readOnly && (
        <div className="mt-3 flex flex-wrap items-center gap-3 rounded-lg bg-fall-bg px-4 py-2.5">
          <span className="min-w-[14rem] flex-1 font-semibold text-fall">
            {check.response_count < check.min_n ? `Only ${check.response_count} answered: no average will show.` : "No one can answer after this."}
          </span>
          <Button variant="secondary" onClick={() => setClosing(false)}>Keep it open</Button>
          <Button variant="outline" busy={pending === "close_team_check"} busyLabel="Closing…" onClick={() => run("close_team_check").then(() => setClosing(false))}>
            Close the survey
          </Button>
        </div>
      )}
      {check?.open && (
        <p className="t-small mt-2 flex flex-wrap items-center gap-x-5 gap-y-2">
          <a href={`/check?team=${teamId}&cycle=${state?.cycle.cycle_id ?? ""}`} target="_blank" rel="noreferrer" className="font-semibold text-action hover:underline">
            See the survey as the team sees it ↗
          </a>
          {presenter && check.response_count < check.min_n && (
            <button type="button" onClick={() => run("add_sample_check_answers")} className="cursor-pointer text-muted underline hover:text-ink">
              {pending === "add_sample_check_answers" ? "Adding…" : "Demo: add 5 sample answers"}
            </button>
          )}
        </p>
      )}
      {sharing && check?.open && !readOnly && (
        <div className="mt-3">
          <ShareLink
            subject="Two questions about what we agreed: 1 minute, anonymous"
            path={`/check?team=${teamId}&cycle=${state?.cycle.cycle_id ?? ""}`}
            message={(url) => `Thanks for meeting. Two questions, 1 to 5: did we do what we said, and did it make a difference? Anonymous, 1 minute. ${url}`}
          />
        </div>
      )}
    </div>
  );
}

/** The goal's yearly values as a small line: it moves once a year and swings on its own, so one review can't read it. */
function Trend({ points }: { points: { year: number; value: string; raw: string }[] }) {
  const w = 200, h = 44, pad = 6;
  const vals = points.map((p) => Number(p.raw));
  const lo = Math.min(...vals), hi = Math.max(...vals);
  const x = (i: number) => pad + (i * (w - 2 * pad)) / (points.length - 1);
  const y = (v: number) => (hi === lo ? h / 2 : pad + ((hi - v) * (h - 2 * pad)) / (hi - lo));
  return (
    <figure className="mt-2" aria-label={`By year: ${points.map((p) => `${p.year} ${p.value}`).join(", ")}`}>
      <svg viewBox={`0 0 ${w} ${h}`} className="h-11 w-full max-w-[220px]" aria-hidden>
        <polyline points={vals.map((v, i) => `${x(i)},${y(v)}`).join(" ")} fill="none" stroke="var(--action)" strokeWidth="2" strokeLinejoin="round" />
        {vals.map((v, i) => (
          <circle key={i} cx={x(i)} cy={y(v)} r={i === vals.length - 1 ? 4 : 3} fill={i === vals.length - 1 ? "var(--action)" : "var(--surface)"} stroke="var(--action)" strokeWidth="1.5" />
        ))}
      </svg>
      <figcaption className="t-caption flex max-w-[220px] justify-between">
        {points.map((p) => (
          <span key={p.year} className="text-center">
            <span className="block font-semibold">{p.value}</span>
            {p.year}
          </span>
        ))}
      </figcaption>
    </figure>
  );
}

