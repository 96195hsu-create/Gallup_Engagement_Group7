"use client";

import { CycleGoalPath } from "@/components/GoalPath";
import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { LockedStep, StepBanner, useStep } from "@/components/flow";
import { ActionBar, Button, CheckIcon, Empty, Note, Page, PageHeader, QPill, Ring, STATUS_TONE, TaskCard } from "@/components/ui";
import { BarAnchor, RouteMap } from "@/components/RouteMap";
import { useAction } from "@/components/useAction";
import { api, type Commitment } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const STATUS: Record<Commitment["progress"], string> = { not_started: "Not started", in_progress: "In progress", done: "Done" };
const WHEN: Record<string, string> = { due_7d: "7 days before", due_1d: "1 day before", overdue: "Overdue", monday_summary: "Monday summary" };

function Toggle({ label, on, onClick }: { label: string; on: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      aria-pressed={on}
      onClick={onClick}
      className={`press t-small inline-flex min-h-9 cursor-pointer items-center gap-1.5 rounded-full px-3 font-semibold ${
        on ? "border border-action bg-tint text-action" : "border border-line bg-surface text-muted"
      }`}
    >
      {on && <CheckIcon />}
      {label}
    </button>
  );
}

function StatusControl({ value, onSelect, label, readOnly }: { value: string; onSelect: (status: string) => void; label: string; readOnly: boolean }) {
  if (readOnly)
    return <p className={`t-small mt-2 inline-flex rounded-lg border px-3 py-1 font-semibold ${STATUS_TONE[value]}`}>{STATUS[value as Commitment["progress"]]}</p>;
  return (
    <div className="mt-2 flex flex-wrap gap-2" role="radiogroup" aria-label={label}>
      {Object.entries(STATUS).map(([status, text]) => (
        <button
          key={status}
          type="button"
          role="radio"
          aria-checked={value === status}
          onClick={() => value !== status && onSelect(status)}
          className={`press inline-flex min-h-10 cursor-pointer items-center gap-1.5 rounded-lg border px-3 font-semibold ${
            value === status ? STATUS_TONE[status] : "border-line bg-surface hover:bg-soft"
          }`}
        >
          {value === status && <CheckIcon />}
          {text}
        </button>
      ))}
    </div>
  );
}

function daysUntil(from: string | undefined, to: string | null | undefined) {
  if (!from || !to) return null;
  return Math.round((Date.parse(to) - Date.parse(from)) / 86_400_000);
}

export default function TrackPage() {
  return (
    <Suspense fallback={null}>
      <TrackContent />
    </Suspense>
  );
}

/** Step 6 of 7: the only place with statuses, due countdowns and reminders (ui_reference M).
 *  Statuses here are provisional; only Confirm review writes the official status. Nothing is sent in Demo 0. */
function TrackContent() {
  const { state, m } = useTeam();
  const track = useData(api.track);
  const { run, feedback, pending } = useAction();
  const router = useRouter();
  const params = useSearchParams();
  const flow = useStep(6);
  const commitments = track?.commitments ?? [];
  const done = commitments.filter((c) => c.progress === "done").length;
  const inProgress = commitments.filter((c) => c.progress === "in_progress").length;
  const review = track?.next_review_date ?? state?.cycle.next_review_date;
  const days = daysUntil(state?.demo_today, review);
  const owners = track?.owner_reminders_on ?? true;
  const monday = track?.monday_summary_on ?? true;
  const settings = (patch: { owner_reminders_on?: boolean; monday_summary_on?: boolean }) =>
    run("reminder_settings", { owner_reminders_on: owners, monday_summary_on: monday, ...patch });
  // The review screen opens with a draft of today's statuses (SPEC 5.2 open_review); after a confirmed review it is read-only.
  // Undo for the last status change on this page (a status is only a value; setting it back is the undo)
  const [last, setLast] = useState<{ id: number; prev: string } | null>(null);
  const setProgress = (id: number, prev: string, progress: string) =>
    run("update_progress", { commitment_id: id, progress }).then((r) => setLast(r?.ok ? { id, prev } : null));
  const undoConfirm = async () => {
    const r = await run("edit_meeting");
    if (r?.ok) router.push("/meeting");
  };
  const openReview = async () => {
    if (!flow.readOnly) {
      const r = await run("open_review");
      if (!r?.ok) return;
    }
    router.push("/review");
  };

  if (!flow.open) return <LockedStep screen={6} title="Track the commitments" />;
  return (
    <Page
      bar={
        <ActionBar next={review ? `Check in with the team on ${review}` : "Check in with the team at the review"}>
          <Button variant="primary" icon="arrow" busy={pending === "open_review"} busyLabel="Opening…" onClick={openReview}>
            {flow.readOnly ? "Go to step 7" : "Open the review"}
          </Button>
        </ActionBar>
      }
    >
      <PageHeader
        step={6}
        title="Track the commitments"
      >
        Put the due dates in your calendar, and come back when something moves.
      </PageHeader>
      <StepBanner screen={6} />
      <CycleGoalPath actions={commitments.length} />
      <RouteMap
        label="Parts of this step"
        finished={flow.readOnly}
        parts={[
          { id: "part-statuses", icon: "list", title: "Keep statuses current", state: flow.readOnly ? "done" : "now" },
          { id: "part-reminders", icon: "bell", title: "Reminders", state: flow.readOnly ? "done" : "optional" },
          { id: "part-review", icon: "next", title: review ? `Review ${review} ↓` : "Open the review ↓", state: flow.readOnly ? "done" : days !== null && days <= 0 ? "now" : "todo" },
        ]}
      />
      {params.get("confirmed") === "1" && !flow.readOnly && (
        <Note className="mt-0">
          Meeting record confirmed. Your commitments are ready to track.{" "}
          <button type="button" onClick={undoConfirm} className="min-h-8 cursor-pointer rounded px-1 font-semibold text-action underline hover:bg-tint">
            Undo: reopen the record
          </button>
        </Note>
      )}

      <TaskCard
        n={1}
        id="part-statuses"
        title="Keep statuses up to date"
        status={flow.readOnly ? "done" : "now"}
        aside={
          commitments.length ? (
            <span className="flex items-center gap-3">
              <Ring done={done} partly={inProgress} total={commitments.length} size={48} />
              {/* F-32: the ring's numbers in words */}
              <span className="t-small text-muted">
                {done} of {commitments.length} done{inProgress ? ` · ${inProgress} in progress` : ""}
              </span>
              {days !== null && (
                <span className={`t-small rounded-full px-2.5 py-0.5 font-semibold ${days <= 0 ? "bg-flag-bg text-flag" : days <= 7 ? "bg-fall-bg text-fall" : "bg-soft text-muted"}`}>
                  Review {days > 0 ? `in ${days} days` : days === 0 ? "today" : `${-days} days ago`}
                </span>
              )}
            </span>
          ) : null
        }
      >
        {/* management by exception: one line when all is well; a late commitment gets its own fix below */}
        {!!commitments.length && track?.status && !flow.readOnly && (
          <p role="status" className={`mb-3 rounded-lg px-3 py-2 font-semibold ${track.status.overdue ? "bg-fall-bg text-ink" : "bg-tint/50 text-ink"}`}>
            <span aria-hidden>{track.status.overdue ? "● " : "✓ "}</span>
            {track.status.message}
          </p>
        )}
        {!!commitments.length && <ShareThePlan />}
        {!commitments.length ? (
          <Empty title={m("EMPTY_STEP_6")} />
        ) : (
          <ul className="space-y-3">
            {commitments.map((c) => (
              <li key={c.commitment_id} className={`rounded-lg border p-3 ${c.overdue && !flow.readOnly ? "border-fall-bar" : "border-line"}`}>
                <p className="flex flex-wrap items-center gap-2">
                  <QPill id={c.item_id} size="sm" />
                  <span className="font-semibold">{c.text}</span>
                </p>
                <p className="t-small mt-1 text-muted">
                  {c.owner ?? "No owner"} · {c.due_date ? `Due ${c.due_date}` : "No due date"}
                </p>
                {c.overdue && !flow.readOnly && (
                  <p className="mt-2 flex flex-wrap items-center gap-2">
                    <span className="t-small rounded-full bg-fall-bg px-2 py-0.5 font-semibold text-ink">Past the due date</span>
                    <Button variant="outline" busy={pending === "update_progress"} onClick={() => setProgress(c.commitment_id, c.progress, "done")}>
                      Mark done
                    </Button>
                    <Button variant="outline" busy={pending === "postpone_due"} onClick={() => run("postpone_due", { commitment_id: c.commitment_id })}>
                      Two more weeks
                    </Button>
                  </p>
                )}
                <StatusControl
                  readOnly={flow.readOnly}
                  label={`Status of: ${c.text}`}
                  value={c.progress}
                  onSelect={(progress) => setProgress(c.commitment_id, c.progress, progress)}
                />
                {last?.id === c.commitment_id && !flow.readOnly && (
                  <button
                    type="button"
                    onClick={() => run("update_progress", { commitment_id: last.id, progress: last.prev }).then(() => setLast(null))}
                    className="t-small mt-1 min-h-8 cursor-pointer rounded px-2 font-semibold text-action underline hover:bg-tint"
                  >
                    Undo
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
        <Note>{m("TRACK_NOTE")}</Note>
        {feedback}
      </TaskCard>

      <TaskCard
        n={2}
        id="part-reminders"
        title="Reminders"
      >
        <div className="flex flex-wrap items-center gap-2">
          <span className="mr-1">To owners:</span>
          <Toggle label="7 days before · 1 day before · overdue" on={owners} onClick={() => !flow.readOnly && settings({ owner_reminders_on: !owners })} />
          <span className="ml-4 mr-1">To you:</span>
          <Toggle label="Monday summary" on={monday} onClick={() => !flow.readOnly && settings({ monday_summary_on: !monday })} />
        </div>
        <ul className="t-small mt-4 space-y-1.5 rounded-lg bg-soft px-4 py-3">
          {track?.reminders.length ? (
            track.reminders.map((r, i) => (
              <li key={`${r.kind}-${r.scheduled_on}-${i}`} className="flex flex-wrap items-baseline gap-x-2">
                <span className="text-muted">
                  {r.scheduled_on} · {WHEN[r.kind] ?? r.kind} ·
                </span>
                <span className="min-w-0 flex-1">{r.text}</span>
                {!flow.readOnly && (
                  <a
                    href={`mailto:?subject=${encodeURIComponent(`Reminder · ${WHEN[r.kind] ?? "team plan"}`)}&body=${encodeURIComponent(r.text)}`}
                    className="font-semibold text-action underline"
                  >
                    Send
                  </a>
                )}
              </li>
            ))
          ) : (
            <li className="text-muted">No reminders scheduled. Owner reminders need an owner and a due date.</li>
          )}
        </ul>
        <Note>{m("REMINDERS_NOTE")}</Note>
      </TaskCard>
      {review && (state?.cycle.stage === 4 || state?.cycle.stage === 5) && (
        <MoveReview current={review} pending={pending === "reschedule_review"} onMove={(date) => run("reschedule_review", { date })} />
      )}
      <BarAnchor id="part-review" />
    </Page>
  );
}

/** SPEC 15.3 Reschedule review: a later date; the reminders follow it. The back end checks the date. */
function MoveReview({ current, pending, onMove }: { current: string; pending: boolean; onMove: (date: string) => void }) {
  const [date, setDate] = useState(current);
  return (
    <div className="mt-6 flex flex-wrap items-end gap-3 rounded-lg border border-line p-4">
      <label className="t-small font-semibold">
        Review date
        <input type="date" value={date} onChange={(e) => setDate(e.target.value)} className="mt-1 block min-h-10 rounded-lg border border-line px-3 font-normal" />
      </label>
      <Button variant="secondary" busy={pending} busyLabel="Moving…" onClick={() => onMove(date)}>
        Move the review
      </Button>
      <span className="t-small text-muted">Reminders move with it.</span>
    </div>
  );
}

/** The plan in the manager's own tools (judges' feedback: workflow integration): a calendar file for Outlook or
 *  Google Calendar, and a short message for Teams or Slack. No account is connected. */
function ShareThePlan() {
  const { teamId } = useTeam();
  const [copied, setCopied] = useState("");
  const copy = async () => {
    try {
      const { text } = await api.planMessage(teamId);
      await navigator.clipboard.writeText(text);
      setCopied("Copied. Paste it into Teams or Slack.");
    } catch {
      setCopied("Couldn't copy. Try again.");
    }
  };
  return (
    <div className="t-small mb-4 flex flex-wrap items-center gap-3">
      <a
        href={`/api/teams/${teamId}/calendar.ics`}
        className="press inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-action px-4 font-semibold text-action hover:bg-tint"
        download
      >
        Add the due dates to my calendar, with reminders
      </a>
      <button type="button" onClick={copy} className="cursor-pointer font-semibold text-action underline">
        Copy the plan as a message
      </button>
      <span className="text-muted" role="status">
        {copied || "No names, no scores"}
      </span>
    </div>
  );
}
