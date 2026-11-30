"use client";

import { ShareLink } from "@/components/ShareLink";
import { LinkedItems } from "@/components/linked";
import { Feedback } from "@/components/Feedback";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ActionBar, Button, DraftLabel, Empty, InfoTip, Page, PageHeader, QPill, Ring, STATUS_NAME, StatusStepper, Tag, TaskCard, TextLink } from "@/components/ui";
import { BarAnchor, Icon } from "@/components/RouteMap";
import { LockedStep, StepBanner, useStep, useUnsaved } from "@/components/flow";
import { useAction } from "@/components/useAction";
import { api, type TeamCheckView } from "@/lib/api";
import { usePresenter } from "@/lib/presenter";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";
import { useItemRoles } from "@/lib/roles";

// The team's two answers are one click each (instructor feedback 2026-10-21); a note in the team's own words is optional.
// Saved as text, e.g. "Partially" or "Partially. Two of three steps done.", so the Review record is unchanged.
const CHOICES = [
  { key: "Yes", on: "border-rise-bar bg-rise-bg text-rise" },
  { key: "Partially", on: "border-fall-bar bg-fall-bg text-fall" },
  { key: "No", on: "border-flag-bar bg-flag-bg text-flag" },
];

const ANSWER_TONE: Record<string, string> = { Yes: "bg-rise-bg text-rise", Partially: "bg-fall-bg text-fall", No: "bg-flag-bg text-flag" };

/** "Partially. Two of three steps done." -> ["Partially", "Two of three steps done."] */
function split(text = "") {
  const [choice, ...rest] = text.split(". ");
  return CHOICES.some((c) => c.key === choice) ? { choice, note: rest.join(". ") } : { choice: "", note: text };
}

function Answer({
  question,
  choice,
  setChoice,
  note,
  setNote,
  readOnly,
  team,
  teamPick,
}: {
  team?: Record<string, number>;
  teamPick?: string;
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
      {team && teamPick && (() => {
        const total = Object.values(team).reduce((x, y) => x + y, 0);
        const counts = CHOICES.filter((c) => team[c.key]).map((c) => `${team[c.key]} ${c.key}`).join(" · ");
        return choice === teamPick ? (
          <span title={`Team: ${counts}`} className="t-small inline-flex w-fit rounded-full bg-tint px-2.5 py-0.5 font-semibold text-action">
            ✓ Team says {teamPick} · {team[teamPick]} of {total}
          </span>
        ) : (
          <span title={`Team: ${counts}`} className="t-small inline-flex w-fit items-center gap-2 rounded-full bg-fall-bg px-2.5 py-0.5 font-semibold text-fall">
            Team says {teamPick} · {team[teamPick]} of {total}
            {!readOnly && (
              <button type="button" onClick={() => setChoice(teamPick)} className="cursor-pointer underline">
                Use it
              </button>
            )}
          </span>
        );
      })()}
      {readOnly ? (
        note && <p className="voice">{note}</p>
      ) : open || note ? (
        <input
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="The team’s words (optional)"
          className="voice px-3"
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
      // nothing chosen yet: the team's majority from the anonymous check is the default (owner decision 2026-11-23)
      const team = review.team_check?.answer_majority ?? {};
      setDidWeDoIt(a.choice || (review.confirmed ? "" : team.did_we_do_it ?? ""));
      setDoNote(a.note);
      setDidItHelp(b.choice || (review.confirmed ? "" : team.did_it_help ?? ""));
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
  const choice = useWhatNext(state?.cycle.cycle_id, state?.cycle.cycle_number ?? 1, review?.draft?.held_date ?? state?.demo_today ?? "");
  const choosing = confirmed && flow.stage === 6;
  const answered = Boolean(didWeDoIt && didItHelp);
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
      {choice.feedback}

      {cards.length > 0 && (
        <LinkedItems
          cards={cards}
          focus={review?.evidence.items ?? []}
          note={review?.evidence.items.length ? "Focus items chosen in the meeting." : "Focus items are marked once the meeting record is confirmed."}
        />
      )}

      <TaskCard n={1} id="part-statuses" status={confirmed || answered ? "done" : "now"} title="Confirm the statuses with the team" aside={
          <span className="flex items-center gap-3">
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
                  <TeamVotes
                    check={review?.team_check ?? null}
                    id={String(c.commitment_id)}
                    chosen={statuses[String(c.commitment_id)] ?? c.progress}
                    differs={m("TEAM_CHECK_DIFFERS")}
                    readOnly={confirmed}
                    onUse={(st) => edit(setStatuses)({ ...statuses, [String(c.commitment_id)]: st })}
                  />
                </span>
                <StatusStepper
                  label={`Status recorded with the team for: ${c.name || c.text}`}
                  readOnly={confirmed}
                  value={statuses[String(c.commitment_id)] ?? c.progress}
                  onSelect={(s) => edit(setStatuses)({ ...statuses, [String(c.commitment_id)]: s })}
                />
              </li>
            ))}
          </ul>
        )}
        <div className="mt-4">
          <TeamCheckBar check={review?.team_check ?? null} teamId={teamId} readOnly={confirmed} run={run} pending={pending} m={m} />
        </div>
      </TaskCard>

      <TaskCard
        n={2}
        id="part-answers"
        title="Record the team’s answers"
        status={confirmed || answered ? "done" : "todo"}
        aside={<InfoTip text={confirmed ? "Confirmed review · read-only." : "Source: the team’s answers at this check-in. Click one for each question; a note is optional. Save draft keeps them for your next visit."} />}
      >
        <div className="grid gap-6 md:grid-cols-2">
          <Answer
            question="Did we do what we said?"
            team={review?.team_check?.answers?.did_we_do_it}
            teamPick={review?.team_check?.answer_majority?.did_we_do_it}
            readOnly={confirmed}
            choice={didWeDoIt}
            setChoice={edit(setDidWeDoIt)}
            note={doNote}
            setNote={edit(setDoNote)}
          />
          <Answer
            question="Did it make a difference?"
            team={review?.team_check?.answers?.did_it_help}
            teamPick={review?.team_check?.answer_majority?.did_it_help}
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
        n={3}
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
                ["Did we do it?", didWeDoIt],
                ["Did it help?", didItHelp],
              ].map(([q, a]) => (
                <div key={q} className="flex items-center justify-between gap-2">
                  <dt>{q}</dt>
                  <dd className={`rounded-full px-3 py-0.5 font-semibold ${a ? ANSWER_TONE[a] : "bg-fall-bg text-fall"}`}>{a || "Not answered"}</dd>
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
        n={4}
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
  const [sharing, setSharing] = useState(false);
  if (readOnly && !check) return null;
  return (
    <div className="rounded-lg border border-line px-4 py-3">
      <div className="flex flex-wrap items-center gap-3">
        <span className="min-w-0 flex-1">
          <span className="block font-semibold">Ask the team, anonymously</span>
          {!check?.shown && <span className="block">A 1-minute form: where each commitment is, and the two questions below.</span>}
        </span>
        {!check ? (
          <Button variant="outline" busy={pending === "open_team_check"} busyLabel="Opening…" onClick={() => run("open_team_check")}>
            Open the team check
          </Button>
        ) : (
          <>
            <span className={`rounded-full px-3 py-1 font-semibold ${check.shown ? "bg-tint text-action" : "bg-soft"}`}>
              {check.shown ? `✓ ${check.response_count} answers in` : `${check.response_count} of ${check.min_n} answers needed to show results`}
            </span>
            {check.open && !readOnly && (
              <Button variant="outline" onClick={() => setSharing(!sharing)}>
                {sharing ? "Hide the link" : "Send the link"}
              </Button>
            )}
          </>
        )}
        <InfoTip text={m("TEAM_CHECK_NOTE")} />
      </div>
      {check?.open && presenter && !check.shown && (
        <button type="button" onClick={() => run("add_sample_check_answers")} className="t-small mt-2 cursor-pointer text-muted underline hover:text-ink">
          {pending === "add_sample_check_answers" ? "Adding…" : "Demo: add 5 sample answers"}
        </button>
      )}
      {sharing && check?.open && !readOnly && (
        <div className="mt-3">
          <ShareLink
            subject="Quick check before our review: 1 minute, anonymous"
            path={`/check?team=${teamId}&cycle=${state?.cycle.cycle_id ?? ""}`}
            message={(url) => `Quick check before our review: where is each thing we agreed, did we do what we said, and did it make a difference? Anonymous, 1 minute. ${url}`}
          />
        </div>
      )}
    </div>
  );
}

/** The team's counts beside the status the manager chose, and a flag when the team's majority differs. */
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

function TeamVotes({ check, id, chosen, differs, onUse, readOnly }: { check: TeamCheckView | null; id: string; chosen: string; differs: string; onUse: (s: string) => void; readOnly: boolean }) {
  const votes = check?.shown ? check.votes[id] : undefined;
  const majority = check?.majority[id];
  if (!votes || !majority) return null;
  const total = Object.values(votes).reduce((a, b) => a + (b ?? 0), 0);
  const counts = (["done", "in_progress", "not_started"] as const)
    .filter((s) => votes[s])
    .map((s) => `${votes[s]} ${STATUS_WORD[s]}`)
    .join(" · ");
  if (majority === chosen)
    return (
      <span title={`Team: ${counts}`} className="t-small mt-1 inline-flex rounded-full bg-tint px-2.5 py-0.5 font-semibold text-action">
        ✓ Team agrees · {votes[majority]} of {total}
      </span>
    );
  return (
    <span title={`${differs}\nTeam: ${counts}`} className="t-small mt-1 inline-flex flex-wrap items-center gap-2 rounded-full bg-fall-bg px-2.5 py-0.5 font-semibold text-fall">
      Team says {STATUS_WORD[majority]} · {votes[majority]} of {total}
      {!readOnly && (
        <button type="button" onClick={() => onUse(majority)} className="cursor-pointer underline">
          Use it
        </button>
      )}
    </span>
  );
}
