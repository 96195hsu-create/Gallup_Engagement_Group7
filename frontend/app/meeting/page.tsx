"use client";

import { useEffect, useState } from "react";
import { DateField } from "@/components/DateField";
import { ActionBar, Button, CheckIcon, Note, Page, PageHeader, TaskCard } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api, errorText } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";
import { MEETING_DATE_KEY, NOTES_KEY, readLocal, writeLocal } from "@/lib/local";

interface Row {
  item: string;
  text: string;
  owner: string;
  due: string;
}

/** The two parts of step 5 are side tabs on one page; switching never leaves it (ui_reference R). */
function SideTabs({ tab, setTab, notesStatus, commitStatus }: { tab: 1 | 2; setTab: (t: 1 | 2) => void; notesStatus: string | null; commitStatus: string | null }) {
  const tabs = [
    { n: 1 as const, name: "Meeting notes", status: notesStatus, done: Boolean(notesStatus) },
    { n: 2 as const, name: "Commitments", status: commitStatus, done: false },
  ];
  return (
    <div>
      <div role="tablist" aria-orientation="vertical" className="flex flex-col gap-2.5">
        {tabs.map((t) => {
          const active = tab === t.n;
          return (
            <button
              key={t.n}
              role="tab"
              aria-selected={active}
              type="button"
              onClick={() => setTab(t.n)}
              className={`press flex cursor-pointer items-center gap-3 rounded-[10px] px-4 py-3.5 text-left ${active ? "border-2 border-brand bg-surface" : "border border-line bg-soft hover:bg-surface"}`}
            >
              <span
                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-[0.875rem] font-semibold ${t.done ? "bg-brand text-white" : "bg-ink text-white"}`}
                aria-hidden
              >
                {t.done ? <CheckIcon /> : t.n}
              </span>
              <span className="leading-tight">
                <span className="block text-[1.0625rem] font-semibold">{t.name}</span>
                <span className={`t-small font-semibold ${t.done ? "text-action" : t.status ? "text-fall" : "text-muted"}`}>{t.status ?? "Not started"}</span>
              </span>
            </button>
          );
        })}
      </div>
      <p className="t-small mt-4 px-1 text-muted">Both parts stay on this page. Nothing is saved as a record until you confirm.</p>
    </div>
  );
}

function SourceOption({ checked, onSelect, title, hint, icon }: { checked: boolean; onSelect: () => void; title: string; hint: string; icon: React.ReactNode }) {
  return (
    <label className={`flex flex-1 cursor-pointer items-center gap-4 rounded-[10px] px-5 py-3.5 ${checked ? "border-2 border-brand bg-tint/50" : "border border-line"}`}>
      <input type="radio" checked={checked} onChange={onSelect} className="h-5 min-h-0 w-5 accent-[var(--brand)]" />
      <span className="text-ink" aria-hidden>
        {icon}
      </span>
      <span className="leading-tight">
        <span className="block font-semibold">{title}</span>
        <span className="t-small text-muted">{hint}</span>
      </span>
    </label>
  );
}

/** Step 5 of 7: AI output is a draft; only Confirm writes a record. */
export default function MeetingPage() {
  const { state, teamId, m } = useTeam();
  const results = useData(api.results);
  const { run, feedback, pending } = useAction();
  const cards = (state?.cycle.step ?? 0) >= 1 ? results?.cards ?? [] : [];
  const [tab, setTab] = useState<1 | 2>(1);
  const [source, setSource] = useState<"type" | "upload">("type");
  const [notes, setNotes] = useState("");
  const [uploadMsg, setUploadMsg] = useState("");
  const [meetingDate, setMeetingDate] = useState("");
  const [reviewDate, setReviewDate] = useState("");
  const [rows, setRows] = useState<Row[]>([{ item: "", text: "", owner: "", due: "" }]);
  const meetingOn = meetingDate || state?.demo_today || "";

  // Notes are kept in this browser as you type (a per-viewer draft; nothing is a record until Confirm).
  // Read after mount (localStorage is not available while the page is pre-rendered).
  useEffect(() => {
    const id = requestAnimationFrame(() => {
      setNotes(readLocal(NOTES_KEY(teamId)));
      setMeetingDate(readLocal(MEETING_DATE_KEY(teamId))); // chosen in step 2, part 3
    });
    return () => cancelAnimationFrame(id);
  }, [teamId]);
  const typeNotes = (v: string) => {
    setNotes(v);
    writeLocal(NOTES_KEY(teamId), v);
  };

  const body = () => ({
    meeting_date: meetingOn,
    notes,
    first_review_date: reviewDate || null, // default (meeting date + 30 days) is set by the server
    commitments: rows
      .filter((r) => r.text.trim())
      .map((r) => ({ item_id: r.item || null, text: r.text, owner_name: r.owner, due_date: r.due || null })),
  });
  const filled = rows.filter((r) => r.text.trim()).length;
  const update = (i: number, patch: Partial<Row>) => setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  // Task 03 A4: the back end reads .txt, .docx and .pdf (2 MB max). The text goes into the notes box to check;
  // nothing is saved until "Confirm meeting record".
  async function upload(file: File | undefined) {
    if (!file) return;
    const bytes = new Uint8Array(await file.arrayBuffer());
    let bin = "";
    for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    try {
      const r = await api.extractNotes(teamId, file.name, btoa(bin));
      if (r.text) {
        typeNotes(r.text);
        setSource("type");
        setUploadMsg(`Read ${file.name}. Check the text in the notes box.`);
      } else {
        setUploadMsg(r.message ?? "");
      }
    } catch (e) {
      setUploadMsg(errorText(e));
    }
  }

  const bar =
    tab === 1 ? (
      <ActionBar label="Part 1 of 2" next="Then check who does what by when">
        <Button variant="primary" icon="arrow" onClick={() => setTab(2)}>
          Check the commitments
        </Button>
      </ActionBar>
    ) : (
      <ActionBar label="Part 2 of 2" next={`Saves the plan and schedules the first review${reviewDate ? ` on ${reviewDate}` : ""}`}>
        <Button variant="dark" busy={pending === "save_meeting_draft"} busyLabel="Saving…" onClick={() => run("save_meeting_draft", body())}>
          Save draft
        </Button>
        <Button variant="primary" icon="arrow" busy={pending === "confirm_meeting"} busyLabel="Confirming…" onClick={() => run("confirm_meeting", body())}>
          Confirm meeting record
        </Button>
      </ActionBar>
    );

  return (
    <Page wide bar={bar}>
      <PageHeader step={5} title="Record what the team decided">
        Add the notes, then check who does what by when.
      </PageHeader>

      <div className="grid items-start gap-6 md:grid-cols-[230px_1fr]">
        <SideTabs tab={tab} setTab={setTab} notesStatus={notes.trim() ? "Notes added" : null} commitStatus={filled ? `${filled} to check` : null} />
        <div className="min-w-0 space-y-6">
          {tab === 1 && (
            <>
              <TaskCard n={1} title="Add the meeting" status={notes.trim() ? "done" : "now"}>
                <div className="flex flex-col gap-3 md:flex-row">
                  <SourceOption
                    checked={source === "type"}
                    onSelect={() => setSource("type")}
                    title="Type or paste notes"
                    hint="Write during or after the meeting"
                    icon={
                      <svg width="20" height="20" viewBox="0 0 20 20">
                        <path d="M13.5 3.5l3 3L7 16H4v-3z" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinejoin="round" />
                      </svg>
                    }
                  />
                  <SourceOption
                    checked={source === "upload"}
                    onSelect={() => setSource("upload")}
                    title="Upload a document"
                    hint="Word, PDF or text file"
                    icon={
                      <svg width="20" height="20" viewBox="0 0 20 20">
                        <path d="M10 13V3.5M6 7l4-4 4 4M3.5 13v3.5h13V13" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
                      </svg>
                    }
                  />
                </div>

                {source === "upload" && (
                  <label className="mt-4 flex cursor-pointer flex-col items-center gap-1 rounded-[10px] border-2 border-dashed border-line bg-soft px-6 py-8 text-center">
                    <span className="font-semibold">Drop a file here or choose one</span>
                    <span className="t-small text-muted">.docx, .pdf or .txt</span>
                    <input type="file" accept=".docx,.pdf,.txt" className="sr-only" onChange={(e) => upload(e.target.files?.[0])} />
                  </label>
                )}
                {uploadMsg && (
                  <p className="t-small mt-3 rounded-lg bg-soft px-4 py-2.5" role="status">
                    {uploadMsg}
                  </p>
                )}

                <div className="mt-5 flex items-center gap-3 text-muted">
                  Meeting date
                  <DateField label="Meeting date" value={meetingOn} onChange={setMeetingDate} className="text-ink" />
                </div>
                <textarea
                  value={notes}
                  onChange={(e) => typeNotes(e.target.value)}
                  rows={6}
                  placeholder={m("EMPTY_SCREEN_3")}
                  aria-label="Meeting notes"
                  className="voice mt-3 w-full resize-y bg-[#fcfcfb] p-4 text-[1.0625rem] leading-relaxed"
                />
                <div className="mt-3 flex flex-wrap items-center gap-3">
                  <Button variant="outline" busy={pending === "organize_notes"} busyLabel="Organizing…" onClick={() => run("organize_notes", body())}>
                    Organize notes
                  </Button>
                  <span className="t-small text-muted">Only what is in your notes is used. Kept in this browser as you type.</span>
                </div>
                {feedback}
              </TaskCard>

              <TaskCard n={2} title="Check what the AI pulled out" status={notes.trim() ? "now" : "todo"}>
                <div className="grid gap-6 md:grid-cols-2">
                  <div>
                    <h3 className="font-semibold">Key points</h3>
                    <p className="t-small mt-2 text-muted">After Organize notes.</p>
                  </div>
                  <div>
                    <h3 className="font-semibold">
                      What the team said <span className="font-normal text-muted">· word for word</span>
                    </h3>
                    <p className="t-small mt-2 text-muted">After Organize notes. Names become “Team member”.</p>
                  </div>
                </div>
                <Note>AI draft · edit before you confirm</Note>
              </TaskCard>
            </>
          )}

          {tab === 2 && (
            <TaskCard n={1} title="Check the commitments" status="now">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="t-small text-left text-muted">
                    <tr className="border-b border-line">
                      <th className="pb-2 pr-3 font-normal">Item</th>
                      <th className="pb-2 pr-3 font-normal">Action</th>
                      <th className="pb-2 pr-3 font-normal">Owner</th>
                      <th className="pb-2 pr-3 font-normal">Due</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r, i) => (
                      <tr key={i} className="border-b border-line">
                        <td className="py-3 pr-3">
                          <select value={r.item} onChange={(e) => update(i, { item: e.target.value })} aria-label="Q12 item" className="px-2 font-semibold">
                            <option value="">Item…</option>
                            {cards.map((c) => (
                              <option key={c.item_id} value={c.item_id}>
                                {c.item_id}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="w-full py-3 pr-3">
                          <input value={r.text} onChange={(e) => update(i, { text: e.target.value })} aria-label="Action" placeholder="What will be done" className="w-full px-3 font-semibold" />
                        </td>
                        <td className="py-3 pr-3">
                          <input
                            value={r.owner}
                            onChange={(e) => update(i, { owner: e.target.value })}
                            aria-label="Owner"
                            placeholder="You or a name"
                            className={`w-36 px-3 font-semibold ${r.owner.trim() && r.owner.trim().toLowerCase() !== "you" ? "bg-tint text-action" : "bg-soft"}`}
                          />
                        </td>
                        <td className="py-3 pr-3">
                          <DateField label="Due date" value={r.due} onChange={(d) => update(i, { due: d })} placeholder="Due date" className="w-40" />
                        </td>
                        <td className="py-3 text-right">
                          <button type="button" onClick={() => setRows(rows.filter((_, j) => j !== i))} className="t-small cursor-pointer text-muted underline hover:text-ink">
                            Remove
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mt-4 flex flex-wrap items-center gap-4">
                <button
                  type="button"
                  onClick={() => setRows([...rows, { item: "", text: "", owner: "", due: "" }])}
                  className="press min-h-10 cursor-pointer rounded-lg border border-dashed border-[#9a9c99] px-4 hover:bg-soft"
                >
                  + Add a commitment
                </button>
                <div className="ml-auto flex items-center gap-3 font-semibold">
                  First review
                  <DateField label="First review" value={reviewDate} onChange={setReviewDate} placeholder="30 days after" className="min-h-11 w-44 font-semibold" />
                </div>
              </div>
              <Note>Plan check runs on save · no review date = 30 days after the meeting</Note>
              {feedback}
            </TaskCard>
          )}
        </div>
      </div>
    </Page>
  );
}
