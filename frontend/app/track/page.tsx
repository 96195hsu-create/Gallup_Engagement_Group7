"use client";

import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { LockedStep, StepBanner, useStep } from "@/components/flow";
import { ActionBar, Button, Empty, InfoTip, Note, StatusStepper, Page, PageHeader, QPill, Ring, TaskCard } from "@/components/ui";
import { BarAnchor } from "@/components/RouteMap";
import { useAction } from "@/components/useAction";
import { api, type Commitment, type TrackData } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";
import { useItemRoles } from "@/lib/roles";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const WHEN: Record<string, string> = { due_7d: "7 days before", due_1d: "1 day before", overdue: "Overdue", monday_summary: "Weekly summary" };

function Toggle({ label, on, onClick }: { label: string; on: boolean; onClick: () => void }) {
  return (
    <button type="button" role="switch" aria-checked={on} onClick={onClick} className="press inline-flex min-h-10 cursor-pointer items-center gap-3 rounded-lg px-1 text-left">
      <span className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${on ? "bg-brand" : "bg-chip"}`} aria-hidden>
        <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all ${on ? "left-[1.375rem]" : "left-0.5"}`} />
      </span>
      <span className={on ? "" : "text-muted"}>{label}</span>
    </button>
  );
}

/** Late rows first, then open ones, done ones last. */
const rank = (c: Commitment, readOnly: boolean) => (c.overdue && !readOnly ? 0 : c.progress === "done" ? 2 : 1);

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
  const roles = useItemRoles();
  const { state, m, teamId } = useTeam();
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
  const lateCount = commitments.filter((c) => c.overdue).length;
  // a column that says the same thing on every row is noise: show it only when it differs
  const mixedItems = new Set(commitments.map((c) => c.item_id)).size > 1;
  const mixedOwners = new Set(commitments.map((c) => c.owner ?? "")).size > 1;
  const owners = track?.owner_reminders_on ?? true;
  const monday = track?.monday_summary_on ?? true;
  const weekday = track?.summary_weekday ?? 0;
  const settings = (patch: { owner_reminders_on?: boolean; monday_summary_on?: boolean; summary_weekday?: number }) =>
    run("reminder_settings", { owner_reminders_on: owners, monday_summary_on: monday, summary_weekday: weekday, ...patch });
  // The review screen opens with a draft of today's statuses (SPEC 5.2 open_review); after a confirmed review it is read-only.
  // Undo for the last status change on this page (a status is only a value; setting it back is the undo)
  const [last, setLast] = useState<{ id: number; prev: string } | null>(null);
  // Change the due date asks first and shows the new date; after it moves, Undo sets the old date back (2026-11-23)
  const [asking, setAsking] = useState<number | null>(null);
  const [moved, setMoved] = useState<{ text: string; from: string; to: string } | null>(null);
  const twoWeeksOn = (due: string) => {
    const today = state?.demo_today ?? due;
    const start = due > today ? due : today;
    const d = new Date(`${start}T00:00:00Z`);
    d.setUTCDate(d.getUTCDate() + 14);
    return d.toISOString().slice(0, 10);
  };
  const [newDue, setNewDue] = useState("");
  const addDays = (iso: string, days: number) => {
    const d = new Date(`${iso}T00:00:00Z`);
    d.setUTCDate(d.getUTCDate() + days);
    return d.toISOString().slice(0, 10);
  };
  const ask = (c: Commitment) => {
    setAsking(c.commitment_id);
    setNewDue(c.due_date ? twoWeeksOn(c.due_date) : "");
  };
  const moveDue = async (c: Commitment) => {
    if (!c.due_date || !newDue) return;
    const r = await run("postpone_due", { commitment_id: c.commitment_id, due_date: newDue });
    setAsking(null);
    if (r?.ok) setMoved({ text: c.text, from: c.due_date, to: newDue });
  };
  const undoMove = async () => {
    if (!moved) return;
    const now = (await api.track(teamId)).commitments.find((c) => c.text === moved.text);
    if (!now) return;
    const r = await run("postpone_due", { commitment_id: now.commitment_id, due_date: moved.from });
    if (r?.ok) setMoved(null);
  };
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
            {flow.readOnly ? "Go to the review" : "Open the review"}
          </Button>
        </ActionBar>
      }
    >
      <PageHeader step={6} title="Track the commitments" />
      <StepBanner screen={6} />
      {params.get("confirmed") === "1" && !flow.readOnly && (
        <Note className="mt-0">
          Meeting record confirmed. Your commitments are ready to track.{" "}
          <a href={`/api/teams/${teamId}/calendar.ics`} download className="mr-2 inline-flex min-h-8 items-center rounded-lg border border-action bg-surface px-3 font-semibold text-action hover:bg-tint">
            Add to calendar
          </a>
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
          <span className="flex items-center gap-2">
            {!mixedItems && commitments[0] && <QPill id={commitments[0].item_id} role={roles[commitments[0].item_id]} size="sm" />}
            {!!commitments.length && <Ring done={done} partly={inProgress} total={commitments.length} size={48} />}
            {lateCount > 0 && !flow.readOnly && <span className="rounded-full bg-fall-bg px-3 py-1 font-semibold text-fall">{lateCount} late</span>}
            {review && (
              <span id="part-review-date" className="scroll-mt-24"><ReviewChip
                date={review}
                days={days}
                canMove={!flow.readOnly && (state?.cycle.stage === 4 || state?.cycle.stage === 5)}
                pending={pending === "reschedule_review"}
                onMove={(date) => run("reschedule_review", { date })}
              /></span>
            )}
            <InfoTip text={m("TRACK_NOTE")} />
          </span>
        }
      >
        {!commitments.length ? (
          <Empty title={m("EMPTY_STEP_6")} />
        ) : (
          <ul className="divide-y divide-line overflow-hidden rounded-lg border border-line">
            {[...commitments]
              .sort((a, b) => rank(a, flow.readOnly) - rank(b, flow.readOnly))
              .map((c) => {
                const late = c.overdue && !flow.readOnly;
                const left = daysUntil(state?.demo_today, c.due_date);
                const isDone = c.progress === "done";
                const when = isDone || left === null ? "" : late ? `${-left} days late` : left === 0 ? "due today" : `due in ${left} day${left === 1 ? "" : "s"}`;
                return (
                  <li
                    key={c.commitment_id}
                    className={`flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 ${late ? "border-l-4 border-l-fall-bar bg-fall-bg/40 pl-3" : ""}`}
                  >
                    {mixedItems && <QPill id={c.item_id} role={roles[c.item_id]} size="sm" />}
                    <span className={`min-w-0 flex-1 ${isDone ? "opacity-60" : ""}`}>
                      <span
                        title={[c.text, c.done_when && `Done when: ${c.done_when}`, c.owner && `Owner: ${c.owner}`, c.due_date && `Due ${c.due_date}`].filter(Boolean).join("\n")}
                        className={`block truncate text-[1.0625rem] font-semibold ${isDone ? "line-through" : ""}`}
                      >{c.name || c.text}</span>
                      <span className="mt-0.5 flex items-center gap-2">
                        {when && <span className={late ? "font-semibold text-fall" : "text-muted"}>{late ? "⚠ " : ""}{when}</span>}
                        {late && asking !== c.commitment_id && (
                          <button
                            type="button"
                            onClick={() => ask(c)}
                            className="cursor-pointer rounded px-1 font-semibold text-action underline hover:bg-tint"
                          >
                            Change the due date
                          </button>
                        )}
                        {moved && moved.text === c.text && (
                          <span className="font-semibold text-action">
                            ✓ Due {shortDate(moved.to)}
                            <button type="button" onClick={undoMove} className="ml-2 cursor-pointer rounded px-1 underline hover:bg-tint">
                              Undo
                            </button>
                          </span>
                        )}
                        {mixedOwners && c.owner && <span className="text-muted">· {c.owner}</span>}
                      </span>
                    </span>
                    {asking === c.commitment_id && c.due_date && (
                      <span role="group" aria-label="Change the due date" className="order-last flex w-full flex-wrap items-center gap-2 rounded-lg border border-line bg-surface px-3 py-2">
                        <span>
                          Move the due date from <b>{shortDate(c.due_date)}</b> to
                        </span>
                        {(() => {
                          const today = state?.demo_today ?? c.due_date;
                          const quick: [string, string][] = [
                            ["1 week", addDays(today, 7)],
                            ["2 weeks", twoWeeksOn(c.due_date)],
                            ...(review && review > today ? ([["Review day", review]] as [string, string][]) : []),
                          ];
                          return quick.map(([label, date]) => (
                            <button
                              key={label}
                              type="button"
                              aria-pressed={newDue === date}
                              onClick={() => setNewDue(date)}
                              className={`cursor-pointer rounded-full border px-3 py-1 font-semibold ${newDue === date ? "border-action bg-tint text-action" : "border-line hover:bg-soft"}`}
                            >
                              {label} · {shortDate(date)}
                            </button>
                          ));
                        })()}
                        <input
                          type="date"
                          aria-label="New due date"
                          value={newDue}
                          min={state?.demo_today}
                          onChange={(e) => setNewDue(e.target.value)}
                          className="min-h-9! w-40! rounded-lg! px-2!"
                        />
                        <Button variant="outline" busy={pending === "postpone_due"} busyLabel="Moving…" onClick={() => moveDue(c)}>
                          {newDue ? `Move to ${shortDate(newDue)}` : "Move it"}
                        </Button>
                        <button type="button" onClick={() => setAsking(null)} className="cursor-pointer rounded px-2 text-muted hover:text-ink hover:underline">
                          Cancel
                        </button>
                      </span>
                    )}
                    <span className="flex shrink-0 items-center gap-2">
                      {last?.id === c.commitment_id && !flow.readOnly && (
                        <button
                          type="button"
                          onClick={() => run("update_progress", { commitment_id: last.id, progress: last.prev }).then(() => setLast(null))}
                          className="cursor-pointer rounded px-2 font-semibold text-action hover:underline"
                        >
                          Undo
                        </button>
                      )}
                      <StatusStepper
                        value={c.progress}
                        readOnly={flow.readOnly}
                        label={`Status of: ${c.name || c.text}`}
                        onSelect={(progress) => setProgress(c.commitment_id, c.progress, progress)}
                      />
                    </span>
                  </li>
                );
              })}
          </ul>
        )}
        {feedback}
      </TaskCard>

      <TaskCard
        n={2}
        id="part-reminders"
        title="Reminders"
        aside={
          <span className="flex items-center gap-2">
            {!!commitments.length && <ShareThePlan />}
            <InfoTip text={m("REMINDERS_NOTE")} />
          </span>
        }
      >
        <div className="flex flex-wrap items-center gap-x-8 gap-y-1">
          <Toggle label="Remind owners before and after the due date" on={owners} onClick={() => !flow.readOnly && settings({ owner_reminders_on: !owners })} />
          <span className="flex items-center gap-2">
            <Toggle label="Send me a weekly summary on" on={monday} onClick={() => !flow.readOnly && settings({ monday_summary_on: !monday })} />
            <select
              aria-label="Summary day"
              value={weekday}
              disabled={flow.readOnly || !monday}
              onChange={(e) => settings({ summary_weekday: Number(e.target.value) })}
              className="min-h-10! w-36! rounded-lg! px-3! font-semibold disabled:opacity-50"
            >
              {DAYS.map((d, i) => (
                <option key={d} value={i}>
                  {d}
                </option>
              ))}
            </select>
          </span>
        </div>
        <ReminderList reminders={track?.reminders ?? []} commitments={commitments} today={state?.demo_today ?? ""} canSend={!flow.readOnly} />
      </TaskCard>
      <BarAnchor id="part-review" />
    </Page>
  );
}

/** The review date as one chip; SPEC 15.3 Reschedule review opens from it (a later date; the back end checks it). */
function ReviewChip({ date, days, canMove, pending, onMove }: { date: string; days: number | null; canMove: boolean; pending: boolean; onMove: (date: string) => void }) {
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState(date);
  const tone = days !== null && days <= 0 ? "bg-flag-bg text-flag" : days !== null && days <= 7 ? "bg-fall-bg text-fall" : "bg-soft text-ink";
  const when = days === null ? "" : days > 0 ? ` · in ${days} days` : days === 0 ? " · today" : ` · ${-days} days ago`;
  if (open)
    return (
      <span className="flex items-center gap-1.5">
        <input type="date" aria-label="Review date" value={value} onChange={(e) => setValue(e.target.value)} className="t-small min-h-8 rounded-md border border-line px-2" />
        <Button variant="primary" busy={pending} busyLabel="Moving…" onClick={() => { onMove(value); setOpen(false); }}>
          Move
        </Button>
        <button type="button" onClick={() => setOpen(false)} className="t-small cursor-pointer px-1 text-muted hover:text-ink" aria-label="Cancel">
          ✕
        </button>
      </span>
    );
  return (
    <button
      type="button"
      disabled={!canMove}
      onClick={() => setOpen(true)}
      title={canMove ? "Move the review" : undefined}
      className={`inline-flex items-center gap-1 rounded-full px-3 py-1 font-semibold ${tone} ${canMove ? "cursor-pointer hover:ring-1 hover:ring-line" : ""}`}
    >
      Review {date.slice(5)}
      {when}
      {canMove && <span aria-hidden className="text-muted">✎</span>}
    </button>
  );
}

/** What each reminder says, in plain words. */
const ABOUT: Record<string, string> = { due_7d: "is due in 7 days", due_1d: "is due tomorrow", overdue: "is past its due date" };

const shortDate = (date: string) => new Date(`${date}T00:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" });

const dayLabel = (date: string, today: string) => {
  const d = daysUntil(today, date);
  if (d === 0) return "Today";
  if (d === 1) return "Tomorrow";
  return new Date(`${date}T00:00:00`).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
};

/** Reminders go out on their own day (user 2026-11-23, option 1): the screen shows them as sent automatically, and
 *  "Send again" opens the manager's email app with the message written. Demo 0 has no real sender
 *  (backend/notifications: NoOpSender), so one line says nothing leaves the app yet; a real sender changes no screen. */
function ReminderList({ reminders, commitments, today, canSend }: { reminders: TrackData["reminders"]; commitments: Commitment[]; today: string; canSend: boolean }) {
  const [later, setLater] = useState(false);
  const [earlier, setEarlier] = useState(false);
  if (!reminders.length) return <p className="mt-3 text-muted">No reminders yet: add an owner and a due date.</p>;
  const sentToday = reminders.filter((r) => r.scheduled_on === today);
  const sentBefore = reminders.filter((r) => r.scheduled_on < today).reverse();
  const next = reminders.filter((r) => r.scheduled_on > today);
  const describe = (r: TrackData["reminders"][number]) => {
    const c = r.kind === "monday_summary" ? null : commitments.find((c) => r.text.includes(c.text));
    return {
      to: r.recipient === "manager" ? "you" : c?.owner ?? "the owner",
      what: c ? `${c.name || c.text} ${ABOUT[r.kind] ?? ""}` : "This week’s progress summary",
      late: r.kind === "overdue",
    };
  };
  const again = (r: TrackData["reminders"][number]) =>
    canSend && (
      <a
        href={`mailto:?subject=${encodeURIComponent(`Reminder · ${WHEN[r.kind] ?? "team plan"}`)}&body=${encodeURIComponent(r.text)}`}
        className="press inline-flex min-h-9 shrink-0 items-center rounded-lg border border-line px-3 font-semibold hover:bg-soft"
      >
        Send again
      </a>
    );
  const row = (r: TrackData["reminders"][number], i: number, when?: string) => {
    const d = describe(r);
    return (
      <li key={`${r.kind}-${r.scheduled_on}-${i}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3">
        <span className="w-28 shrink-0 font-semibold text-action">✓ Sent{when ? ` ${when}` : ""}</span>
        <span className="min-w-0 flex-1">
          <span className="block font-semibold">To {d.to}</span>
          <span className={d.late ? "text-flag" : ""}>{d.what}</span>
        </span>
        {again(r)}
      </li>
    );
  };
  return (
    <div className="mt-5">
      <p className="flex flex-wrap items-center gap-2 text-[1.0625rem] font-semibold">
        {sentToday.length ? `Sent automatically today · ${sentToday.length}` : "Nothing sent today"}
        <span className="t-small rounded-full bg-soft px-2.5 py-0.5 font-normal text-muted">Demo: nothing leaves the app yet</span>
      </p>
      <p className="mb-2 text-muted">Each reminder goes out on its day. Use Send again only if you want to remind someone yourself.</p>
      {sentToday.length > 0 && <ul className="divide-y divide-line rounded-lg border border-line">{sentToday.map((r, i) => row(r, i))}</ul>}
      <div className="mt-3 flex flex-wrap gap-x-6 gap-y-1">
        {next.length > 0 && (
          <button type="button" onClick={() => setLater(!later)} className="cursor-pointer font-semibold text-action hover:underline" aria-expanded={later}>
            {later ? "Hide scheduled" : `Scheduled · next one ${dayLabel(next[0].scheduled_on, today) === "Tomorrow" ? "tomorrow" : `on ${dayLabel(next[0].scheduled_on, today)}`} · ${next.length} in all`}
          </button>
        )}
        {sentBefore.length > 0 && (
          <button type="button" onClick={() => setEarlier(!earlier)} className="cursor-pointer font-semibold text-action hover:underline" aria-expanded={earlier}>
            {earlier ? "Hide sent earlier" : `Sent earlier · ${sentBefore.length}`}
          </button>
        )}
      </div>
      {later && (
        <ul className="mt-2 space-y-1">
          {next.map((r, i) => {
            const d = describe(r);
            return (
              <li key={`${r.kind}-${r.scheduled_on}-${i}`} className="flex gap-4">
                <span className="w-28 shrink-0 text-muted">{dayLabel(r.scheduled_on, today)}</span>
                <span>
                  To {d.to}: <span className={d.late ? "text-flag" : ""}>{d.what}</span>
                </span>
              </li>
            );
          })}
        </ul>
      )}
      {earlier && <ul className="mt-2 divide-y divide-line rounded-lg border border-line">{sentBefore.map((r, i) => row(r, i, shortDate(r.scheduled_on)))}</ul>}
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
      setCopied("ok");
    } catch {
      setCopied("fail");
    }
  };
  return (
    <span className="flex items-center gap-1.5">
      <a href={`/api/teams/${teamId}/calendar.ics`} download className="press inline-flex min-h-8 items-center rounded-md border border-line px-2.5 font-semibold hover:bg-soft" title="A weekly check, the due dates and the review, each with its reminder, for Outlook or Google Calendar">
        Add to calendar
      </a>
      <button type="button" onClick={copy} className="press inline-flex min-h-9 cursor-pointer items-center rounded-lg border border-line px-3 font-semibold hover:bg-soft" title="No names, no scores">
        {copied === "ok" ? "Copied" : copied === "fail" ? "Couldn't copy, try again" : "Copy as message"}
      </button>
    </span>
  );
}
