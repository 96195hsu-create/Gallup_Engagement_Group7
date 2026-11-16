"use client";

import { CycleGoalPath } from "@/components/GoalPath";
import { useEffect, useState } from "react";
import { DateField } from "@/components/DateField";
import { LockedStep, StepBanner, useStep, useUnsaved } from "@/components/flow";
import { ActionBar, Button, ButtonLink, DraftLabel, Note, Page, PageHeader, Tag, TaskCard } from "@/components/ui";
import { BarAnchor, RouteMap } from "@/components/RouteMap";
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

/** Step 3 of 7, optional (SPEC 15.2): invite the team. Simulated: no email or calendar invitation is sent. */
export default function InvitePage() {
  const { teamId, state } = useTeam();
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
  const [freeBusy, setFreeBusy] = useState<InviteData["free_busy"]>(null);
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

  // Simulated free/busy for the chosen date and time (counts only)
  useEffect(() => {
    if (!day || !time) return;
    let live = true;
    api
      .invite(teamId, day, time)
      .then((r) => live && setFreeBusy(r.free_busy))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, [teamId, day, time]);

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
    }
  };

  if (!flow.open) return <LockedStep screen={3} title="Invite the team" />;
  const locked = flow.readOnly || Boolean(sent);
  const total = sent
    ? Object.entries(sent.replies)
        .filter(([k]) => k !== "reminded_on")
        .reduce((a, [, v]) => a + Number(v), 0)
    : 0;

  return (
    <Page
      bar={
        flow.readOnly ? undefined : sent ? (
          <ActionBar next="Optional: ask the team for questions before the meeting">
            <ButtonLink href="/meeting">Go to step 5</ButtonLink>
            <ButtonLink href="/input" variant="primary" icon="arrow">
              Gather input
            </ButtonLink>
          </ActionBar>
        ) : (
          <ActionBar next="Saves you writing the invitation · optional">
            <ButtonLink href="/meeting">Skip to step 5</ButtonLink>
            <Button variant="primary" icon="arrow" busy={pending === "send_invite"} busyLabel="Sending…" onClick={send}>
              Send invitation
            </Button>
          </ActionBar>
        )
      }
    >
      <PageHeader step={3} title="Invite the team" pills={<Tag>Optional</Tag>}>
        Pick a time most people are free. The invitation is written for you: check it and send.
      </PageHeader>
      <StepBanner screen={3} />
      <CycleGoalPath />
      <RouteMap
        label="Parts of this step"
        finished={flow.readOnly}
        parts={[
          { id: "part-when", icon: "calendar", title: "When and where", state: locked ? "done" : "now" },
          { id: "part-invitation", icon: "mail", title: "The invitation", state: locked ? "done" : text.trim() ? "now" : "todo" },
          sent
            ? { id: "part-replies", icon: "people", title: "Replies", state: "done" }
            : { id: "part-send", icon: "next", title: "Send ↓", state: text.trim() ? "now" : "todo" },
        ]}
      />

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
        <p className="t-small mt-3">
          {freeBusy ? (
            <>
              <span className="font-semibold">
                {freeBusy.free} of {freeBusy.total}
              </span>{" "}
              people are free at this time <span className="text-muted">(counts only, no names)</span>
            </>
          ) : (
            <span className="text-muted">Choose a date and time to see how many people are free.</span>
          )}
        </p>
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
          {sent ? `Sent on ${sent.sent_on} as shown.` : "No survey results go in the invitation: only when, how long and where."}
        </Note>
        {!sent && feedback}
      </TaskCard>

      {sent && (
        <TaskCard n={3} id="part-replies" title="Replies" aside={<span className="t-small text-muted">Sent {sent.sent_on}</span>}>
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
          {!flow.readOnly && sent.replies.no_reply > 0 && (
            <div className="mt-4 flex items-center gap-3">
              <Button variant="outline" busy={pending === "remind_invite"} busyLabel="Reminding…" onClick={() => run("remind_invite")}>
                Remind those who haven’t replied
              </Button>
              {sent.replies.reminded_on && (
                <span className="t-small text-muted">Reminder recorded on {sent.replies.reminded_on}</span>
              )}
            </div>
          )}
          <p className="t-small mt-3">
            <a href={`/api/teams/${teamId}/calendar.ics`} className="font-semibold text-action underline" download>
              Add the meeting to my calendar (.ics)
            </a>{" "}
            <span className="text-muted">· No one is named in the replies.</span>
          </p>
          {feedback}
        </TaskCard>
      )}
      <BarAnchor id="part-send" />
    </Page>
  );
}
