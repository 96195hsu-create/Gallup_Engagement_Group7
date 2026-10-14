"use client";

import { useState } from "react";
import { BottomBar, Button, Fold, Note, Panel, StepHeader } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { useTeam } from "@/lib/team";

interface Row {
  text: string;
  owner: string;
  due: string;
}

/** Step 3 of 4: AI output is a draft; only Confirm writes a record. */
export default function MeetingPage() {
  const { state, m } = useTeam();
  const { run, feedback, pending } = useAction();
  const [notes, setNotes] = useState("");
  const [meetingDate, setMeetingDate] = useState("");
  const [reviewDate, setReviewDate] = useState("");
  const [rows, setRows] = useState<Row[]>([{ text: "", owner: "", due: "" }]);
  const meetingOn = meetingDate || state?.demo_today || "";
  const body = () => ({
    meeting_date: meetingOn,
    notes,
    first_review_date: reviewDate || null, // default (meeting date + 30 days) is set by the server when built
    commitments: rows.filter((r) => r.text.trim()).map((r) => ({ text: r.text, owner_name: r.owner, due_date: r.due || null })),
  });
  const update = (i: number, patch: Partial<Row>) => setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  return (
    <div className="mx-auto max-w-[980px] space-y-6">
      <StepHeader step={3} title="Record what the team decided">
        Paste your notes, check the commitments, then confirm. Nothing is saved as a record until you confirm.
      </StepHeader>

      <Panel
        title="1  Paste your notes"
        aside={
          <label className="t-small flex items-center gap-2 text-muted">
            Meeting date
            <input type="date" value={meetingOn} onChange={(e) => setMeetingDate(e.target.value)} className="px-2 text-ink" />
          </label>
        }
      >
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={9}
          placeholder={m("EMPTY_SCREEN_3")}
          aria-label="Meeting notes"
          className="voice w-full resize-y p-4 text-[1.05rem] leading-relaxed"
        />
        <div className="mt-3">
          <Button busy={pending === "organize_notes"} busyLabel="Organizing…" onClick={() => run("organize_notes", body())}>
            Organize notes
          </Button>
        </div>
        {feedback}
      </Panel>

      <Panel title="2  Check the commitments">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="t-caption text-left text-muted">
              <tr>
                <th className="pb-2 font-normal">Action</th>
                <th className="pb-2 font-normal">Owner</th>
                <th className="pb-2 font-normal">Due</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i} className="border-t border-line">
                  <td className="py-2 pr-2"><input value={r.text} onChange={(e) => update(i, { text: e.target.value })} aria-label="Action" className="w-full px-3" /></td>
                  <td className="py-2 pr-2"><input value={r.owner} onChange={(e) => update(i, { owner: e.target.value })} aria-label="Owner" className="w-36 px-3" /></td>
                  <td className="py-2 pr-2"><input type="date" value={r.due} onChange={(e) => update(i, { due: e.target.value })} aria-label="Due date" className="px-2" /></td>
                  <td className="py-2 text-right">
                    <button type="button" onClick={() => setRows(rows.filter((_, j) => j !== i))} className="t-small cursor-pointer text-muted underline hover:text-ink">Remove</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-4">
          <button type="button" onClick={() => setRows([...rows, { text: "", owner: "", due: "" }])} className="t-small cursor-pointer font-semibold text-action underline">
            Add a commitment
          </button>
          <label className="t-small ml-auto flex items-center gap-2 text-muted">
            First review
            <input type="date" value={reviewDate} onChange={(e) => setReviewDate(e.target.value)} className="px-2 text-ink" />
          </label>
        </div>
        <Note>The plan check (owners, due dates, how much you own yourself) runs when you save or confirm.</Note>
      </Panel>

      <Fold title="What the team said">
        <p className="text-muted">The team’s reasons appear here in their own words after you organize the notes. Nothing is added that isn’t in your notes.</p>
      </Fold>

      <BottomBar next="Confirming saves the plan and schedules the first review.">
        <Button busy={pending === "save_meeting_draft"} busyLabel="Saving…" onClick={() => run("save_meeting_draft", body())}>Save draft</Button>
        <Button primary busy={pending === "confirm_meeting"} busyLabel="Confirming…" onClick={() => run("confirm_meeting", body())}>
          Confirm meeting record
        </Button>
      </BottomBar>
    </div>
  );
}
