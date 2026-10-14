"use client";

import { useState } from "react";
import { Button, Note, PageTitle, Panel } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { useTeam } from "@/lib/team";

interface Row {
  text: string;
  owner: string;
  due: string;
}

/** Screen 3: After the meeting. AI output is a draft; only Confirm writes a record. */
export default function MeetingPage() {
  const { state, m } = useTeam();
  const { run, feedback } = useAction();
  const [notes, setNotes] = useState("");
  const [meetingDate, setMeetingDate] = useState<string>("");
  const [reviewDate, setReviewDate] = useState<string>("");
  const today = state?.demo_today ?? "";
  const meetingOn = meetingDate || today;
  // First review date default: meeting date + REVIEW_DEFAULT_DAYS (30, SPEC 2.4). Display default only.
  const defaultReview = meetingOn ? new Date(Date.parse(meetingOn) + 30 * 86400000).toISOString().slice(0, 10) : "";
  const body = () => ({
    meeting_date: meetingOn,
    notes,
    first_review_date: reviewDate || defaultReview,
    commitments: rows.filter((r) => r.text.trim()).map((r) => ({ text: r.text, owner_name: r.owner, due_date: r.due || null })),
  });
  const [rows, setRows] = useState<Row[]>([{ text: "", owner: "", due: "" }]);
  const manager = (state?.team.manager_name ?? "").toLowerCase();
  // Display preview only; the plan check that counts is computed by the server.
  const isManager = (o: string) => ["me", "i", "manager", manager, manager.split(" ")[0]].includes(o.trim().toLowerCase());
  const owned = rows.filter((r) => r.owner.trim());
  const managerShare = owned.length ? owned.filter((r) => isManager(r.owner)).length / owned.length : 0;

  const update = (i: number, patch: Partial<Row>) => setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  return (
    <div className="mx-auto max-w-[1080px] space-y-6">
      <PageTitle
        title="After the meeting"
        subtitle={m("EMPTY_SCREEN_3")}
        aside={
          <label className="t-small flex items-center gap-2 text-muted">
            Meeting date
            <input type="date" value={meetingOn} onChange={(e) => setMeetingDate(e.target.value)} className="px-3 py-1.5 text-ink" />
          </label>
        }
      />

      <div className="grid grid-cols-2 gap-6">
        <Panel title="Your notes">
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={13}
            placeholder="Paste your notes from the team conversation."
            aria-label="Meeting notes"
            className="voice w-full resize-none p-4 text-[1rem] leading-relaxed"
          />
          <div className="mt-4">
            <Button primary onClick={() => run("organize_notes", body())}>
              Organize notes
            </Button>
          </div>
        </Panel>

        <Panel title="What the team said">
          <p className="t-small text-muted">
            The team&apos;s reasons appear here in their own words, with the items they chose to work on. Nothing is added that isn&apos;t in your notes.
          </p>
        </Panel>
      </div>

      <Panel title="Commitments">
        <table className="t-small w-full">
          <thead className="t-caption text-left text-muted">
            <tr>
              <th className="pb-2 font-normal">What the team will do</th>
              <th className="pb-2 font-normal">Owner</th>
              <th className="pb-2 font-normal">Due</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i} className="border-t border-line">
                <td className="py-2 pr-3">
                  <input value={r.text} onChange={(e) => update(i, { text: e.target.value })} aria-label="Commitment" className="w-full px-3 py-1.5" />
                </td>
                <td className="py-2 pr-3">
                  <div className="flex items-center gap-2">
                    <input value={r.owner} onChange={(e) => update(i, { owner: e.target.value })} aria-label="Owner" className="w-36 px-3 py-1.5" />
                    {r.owner.trim() && (
                      <span className={`t-caption rounded-full px-2 py-0.5 font-medium ${isManager(r.owner) ? "bg-mid-bg text-mid" : "bg-high-bg text-high"}`}>
                        {isManager(r.owner) ? "You" : "Team"}
                      </span>
                    )}
                  </div>
                </td>
                <td className="py-2 pr-3">
                  <input type="date" value={r.due} onChange={(e) => update(i, { due: e.target.value })} aria-label="Due date" className="px-3 py-1.5" />
                </td>
                <td className="py-2 text-right">
                  <button onClick={() => setRows(rows.filter((_, j) => j !== i))} className="t-caption text-muted hover:text-ink">
                    Remove
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <button onClick={() => setRows([...rows, { text: "", owner: "", due: "" }])} className="t-small mt-3 font-medium text-action hover:underline">
          Add a commitment
        </button>

        <div className="mt-6">
          <div className="t-caption mb-1.5 flex justify-between text-muted">
            <span>Owned by you</span>
            <span>Owned by the team</span>
          </div>
          <div className="flex h-1.5 overflow-hidden rounded-full bg-high-bg">
            <div className="rounded-full bg-mid transition-[width] duration-300" style={{ width: `${managerShare * 100}%` }} />
          </div>
          <Note>A plan works best when the team owns most of it.</Note>
        </div>
      </Panel>

      <div className="flex items-center justify-end gap-3">
        <label className="t-small mr-auto flex items-center gap-2 text-muted">
          First review date
          <input type="date" value={reviewDate || defaultReview} onChange={(e) => setReviewDate(e.target.value)} className="px-3 py-1.5 text-ink" />
        </label>
        <Button onClick={() => run("save_meeting_draft", body())}>Save meeting draft</Button>
        <Button primary onClick={() => run("confirm_meeting", body())}>
          Confirm meeting record
        </Button>
      </div>
      {feedback}
    </div>
  );
}
