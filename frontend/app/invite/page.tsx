"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { DateField } from "@/components/DateField";
import { LockedStep, StepBanner, useStep, useUnsaved } from "@/components/flow";
import { ActionBar, Button, ButtonLink, DraftLabel, Note, Page, PageHeader, Tag, TaskCard } from "@/components/ui";
import { BarAnchor } from "@/components/RouteMap";
import { useAction } from "@/components/useAction";
import { api, type InviteData } from "@/lib/api";
import { MEETING_DATE_KEY, readLocal, writeLocal } from "@/lib/local";
import { useTeam } from "@/lib/team";
import { tomorrow } from "@/lib/format";
import { useData } from "@/lib/useData";

// 08:00 to 17:30 every 30 minutes, 24-hour clock
const TIMES = Array.from({ length: 20 }, (_, i) => `${String(8 + Math.floor(i / 2)).padStart(2, "0")}:${i % 2 ? "30" : "00"}`);

const REPLIES: [keyof NonNullable<InviteData["sent"]>["replies"], string, string][] = [
  ["accepted", "Accepted", "bg-brand"],
  ["maybe", "Maybe", "bg-fall-bar"],
  ["declined", "Declined", "bg-flag-bar"],
  ["no_reply", "No reply", "bg-chip"],
];

/** Opens the manager's own email app with the text filled in (user decision 2026-11-16: the app sends nothing itself). */
function openEmail(subject: string, body: string) {
  window.location.href = `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}

/** Downloads the meeting as a calendar file, to open in Outlook or Google Calendar and send to the team from there. */
function downloadMeeting(teamId: string) {
  const a = document.createElement("a");
  a.href = `/api/teams/${teamId}/invite.ics`;
  a.download = "";
  a.click();
}

/** Step 3 of 7, optional (SPEC 15.2): invite the team from the manager's own email app and calendar. */
export default function InvitePage() {
  const { teamId, state } = useTeam();
  const router = useRouter();
  const flow = useStep(3);
  const invite = useData(api.invite);
  const { run, feedback, pending } = useAction();
  const [day, setDay] = useState("");
  const [time, setTime] = useState("");
  const [length, setLength] = useState<number | null>(null);
  const [place, setPlace] = useState("");
  const [subject, setSubject] = useState("");
  const [text, setText] = useState("");
  const [dirty, setDirty] = useState(false);
  const [counts, setCounts] = useState<Record<string, string>>({});
  const sent = invite?.sent ?? null;
  useUnsaved(dirty && !sent);

  // Fields start from the saved draft, else the meeting date chosen in step 2 and the kit's length.
  useEffect(() => {
    if (!invite || dirty) return;
    const id = requestAnimationFrame(() => {
      const d = invite.sent ?? invite.draft;
      setDay(d?.meeting_date ?? invite.defaults.meeting_date ?? readLocal(MEETING_DATE_KEY(teamId)));
      setTime(d?.start_time ?? invite.defaults.start_time);
      setLength(d?.length_min ?? invite.defaults.length_min);
      setPlace(d?.location ?? invite.defaults.location);
      const msg = invite.sent?.message ?? invite.draft;
      setSubject(msg?.subject ?? "");
      setText(msg?.body ?? "");
    });
    return () => cancelAnimationFrame(id);
  }, [invite, dirty, teamId]);

  const edit =
    <T,>(set: (v: T) => void) =>
    (v: T) => {
      setDirty(true);
      set(v);
    };
  const details = () => ({ meeting_date: day, start_time: time, length_min: length, location: place });
  const draftIt = async () => {
    const r = await run("draft_invite", details());
    if (r?.ok) setDirty(false);
  };
  const send = async () => {
    const r = await run("send_invite", { ...details(), subject, body: text });
    if (r?.ok) {
      setDirty(false);
      writeLocal(MEETING_DATE_KEY(teamId), day); // step 5's default meeting date
      downloadMeeting(teamId);
      openEmail(subject, text);
      // done here: back to "Get ready" in step 2, where it is now ticked (user request 2026-11-17); a moment's wait
      // lets the email app and the calendar file open first
      setTimeout(() => router.push("/kit?part=3"), 600);
    }
  };
  const remind = async () => {
    openEmail(`Reminder: ${subject}`, `A reminder about our team conversation. Please reply to the invitation if you haven't yet.\n\n${text}`);
    await run("remind_invite");
  };
  const recordReplies = () =>
    run("record_replies", Object.fromEntries(REPLIES.slice(0, 3).map(([k]) => [k, Number(counts[k] ?? sent?.replies[k] ?? 0)])));

  if (!flow.open) return <LockedStep screen={3} title="Invite the team" />;
  const locked = flow.readOnly || Boolean(sent);
  const total = sent ? REPLIES.reduce((a, [k]) => a + Number(sent.replies[k]), 0) : 0;

  return (
    <Page
      bar={
        // always a way back to "Get ready" in step 2, where steps 3 and 4 start (user request 2026-11-17)
        flow.readOnly ? (
          <ActionBar next="Invite and Gather input start from Get ready in Plan the meeting">
            <ButtonLink href="/kit?part=3" variant="dark">
              Back to Plan the meeting
            </ButtonLink>
          </ActionBar>
        ) : sent ? (
          // steps 3 and 4 branch off "Get ready" in step 2: finishing goes back there, never on to step 5
          <ActionBar next="Optional next: ask the team for questions">
            <ButtonLink href="/input" variant="dark">
              Gather input
            </ButtonLink>
            <ButtonLink href="/kit?part=3" variant="primary" icon="arrow">
              Done, back to Plan the meeting
            </ButtonLink>
          </ActionBar>
        ) : (
          // the green button goes back to where step 3 started (user request 2026-11-17); sending is the card's choice
          <ActionBar next="Saves you writing the invitation · optional">
            <Button variant="dark" busy={pending === "send_invite"} busyLabel="Opening…" onClick={send}>
              Send from my email app
            </Button>
            <ButtonLink href="/kit?part=3" variant="primary" icon="arrow">
              Back to Plan the meeting
            </ButtonLink>
          </ActionBar>
        )
      }
    >
      <PageHeader step={3} title="Invite the team" />
      <StepBanner screen={3} />

      <TaskCard n={1} id="part-when" title="When and where" status={locked ? "done" : "now"}>
        <div className="flex flex-wrap items-end gap-4">
          <label className="flex flex-col gap-1">
            <span className="t-small text-muted">Date</span>
            {locked ? (
              <span className="font-semibold">{day}</span>
            ) : (
              <DateField label="Meeting date" value={day} min={tomorrow(state?.demo_today)} onChange={edit(setDay)} className="min-h-11" />
            )}
          </label>
          <label className="flex flex-col gap-1">
            <span className="t-small text-muted">Start time</span>
            {/* a list, not <input type="time">: the browser's picker follows the computer's language; the app is English */}
            <select value={time} disabled={locked} onChange={(e) => edit(setTime)(e.target.value)} className="min-h-11 px-3 font-semibold">
              {TIMES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1">
            <span className="t-small text-muted">Length</span>
            <select value={length ?? ""} disabled={locked} onChange={(e) => edit(setLength)(Number(e.target.value))} className="min-h-11 px-3 font-semibold">
              {(invite?.length_options ?? []).map((n) => (
                <option key={n} value={n}>
                  {n} minutes
                </option>
              ))}
            </select>
          </label>
          <label className="flex min-w-[200px] flex-1 flex-col gap-1">
            <span className="t-small text-muted">Place</span>
            <input
              value={place}
              readOnly={locked}
              onChange={(e) => edit(setPlace)(e.target.value)}
              placeholder="Room or video link"
              className="min-h-11 px-3"
            />
          </label>
        </div>
      </TaskCard>

      <TaskCard
        n={2}
        id="part-invitation"
        status={locked ? "done" : text.trim() ? "now" : "todo"}
        title="The invitation"
        aside={invite?.draft && !sent ? invite.draft.source === "model" ? <DraftLabel /> : <Tag>Template</Tag> : undefined}
      >
        {!locked && (
          <Button variant="outline" busy={pending === "draft_invite"} busyLabel="Drafting…" onClick={draftIt}>
            {invite?.draft ? "Draft again" : "Draft the invitation"}
          </Button>
        )}
        <div className="mt-3 space-y-3">
          <input
            value={subject}
            readOnly={locked}
            onChange={(e) => edit(setSubject)(e.target.value)}
            placeholder="Subject"
            aria-label="Subject"
            className="min-h-11 w-full px-3 font-semibold"
          />
          <textarea
                data-gramm="false"
                data-gramm_editor="false"
                data-enable-grammarly="false"
            value={text}
            readOnly={locked}
            onChange={(e) => edit(setText)(e.target.value)}
            rows={6}
            placeholder="Write the invitation, or draft one and edit it"
            aria-label="Invitation text"
            className="voice w-full p-3"
          />
        </div>
        <Note>
          {sent
            ? `Sent on ${sent.sent_on} as shown.`
            : "Send opens your email app with this text, and downloads the meeting for your calendar. Add the team as recipients, attach or open the calendar file, and press Send. No survey results go in the invitation."}
        </Note>
        {!sent && feedback}
      </TaskCard>

      {sent && (
        <TaskCard n={3} id="part-replies" title="Replies" aside={<span className="t-small text-muted">Sent {sent.sent_on}</span>}>
          {sent.replies.recorded && (
            <>
              <div className="flex h-3 overflow-hidden rounded-full" aria-hidden>
                {REPLIES.map(([k, , color]) => (
                  <span key={k} className={color} style={{ width: `${total ? (Number(sent.replies[k]) / total) * 100 : 0}%` }} />
                ))}
              </div>
              <ul className="mt-3 flex flex-wrap gap-x-6 gap-y-1">
                {REPLIES.map(([k, label]) => (
                  <li key={k}>
                    <span className="font-semibold">{sent.replies[k]}</span> <span className="text-muted">{label}</span>
                  </li>
                ))}
              </ul>
            </>
          )}
          {!flow.readOnly && (
            <div className="mt-4">
              <p className="t-small text-muted">Enter the reply counts from your calendar.</p>
              <div className="mt-2 flex flex-wrap items-end gap-3">
                {REPLIES.slice(0, 3).map(([k, label]) => (
                  <label key={k} className="t-small flex flex-col gap-1">
                    {label}
                    <input
                      type="number"
                      min={0}
                      inputMode="numeric"
                      value={counts[k] ?? String(sent.replies[k])}
                      onChange={(e) => setCounts({ ...counts, [k]: e.target.value })}
                      className="min-h-10 w-24 px-3"
                    />
                  </label>
                ))}
                <Button variant="outline" busy={pending === "record_replies"} busyLabel="Saving…" onClick={recordReplies}>
                  Save replies
                </Button>
              </div>
            </div>
          )}
          {!flow.readOnly && sent.replies.no_reply > 0 && (
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <Button variant="secondary" busy={pending === "remind_invite"} busyLabel="Opening…" onClick={remind}>
                Send a reminder from my email app
              </Button>
              {sent.replies.reminded_on && <span className="t-small text-muted">Reminder sent on {sent.replies.reminded_on}</span>}
            </div>
          )}
          <p className="t-small mt-3 flex flex-wrap gap-x-4 gap-y-1">
            <a href={`/api/teams/${teamId}/invite.ics`} className="font-semibold text-action underline" download>
              Download the meeting for my calendar (.ics)
            </a>
            {!flow.readOnly && (
              <button type="button" className="cursor-pointer font-semibold text-action underline" onClick={() => openEmail(subject, text)}>
                Open the invitation in my email app again
              </button>
            )}
          </p>
          {feedback}
        </TaskCard>
      )}
      <BarAnchor id="part-send" />
    </Page>
  );
}
