"use client";

import { GoalPath } from "@/components/GoalPath";
import { Feedback } from "@/components/Feedback";
import { useEffect, useState, useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";
import { DateField } from "@/components/DateField";
import { LockedStep, StepBanner, useStep, useUnsaved } from "@/components/flow";
import { ActionBar, ButtonLink, Button, CheckIcon, DraftLabel, Note, Page, PageHeader, QPill, TaskCard } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api, errorText, type CardRow, type Member } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { splitPercentile } from "@/lib/format";
import { useData } from "@/lib/useData";
import { MEETING_DATE_KEY, NOTES_KEY, readLocal, writeLocal } from "@/lib/local";

interface Row {
  item: string; // one of the focus items
  text: string;
  owner: string; // member_id from the team member list, or "" for none
  due: string;
  ai?: boolean; // "AI suggestion": a commitment proposed by the notes extraction, waiting for Accept / Remove
  dueAi?: boolean; // the due date (only) is an AI suggestion; Remove clears the date, not the commitment
  commitmentId?: number; // a brought carry-over keeps its commitment id (SPEC 5.2)
  carriedOver?: boolean; // brought from an earlier cycle; exempt from the focus-item link rule
  cycle?: number; // SPEC 15.1: one meeting for several cycles; the row goes to this other active cycle
}

const EMPTY_ROW: Row = { item: "", text: "", owner: "", due: "" };

/** "Edit team list" (SPEC v1.7 6.6 Step 5): names kept in this app only, used to choose owners. */
function TeamListEditor({ members, onSave, onClose }: { members: Member[]; onSave: (names: string[]) => Promise<string | null>; onClose: () => void }) {
  const [names, setNames] = useState(members.filter((p) => !p.is_manager).map((p) => p.display_name));
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const add = () => {
    if (draft.trim()) setNames([...names, draft.trim()]);
    setDraft("");
  };
  return (
    <div className="settle mt-4 rounded-lg border border-line bg-soft p-4" role="group" aria-label="Edit team list">
      <p className="t-small text-muted">Names stay in this app. They are only used to pick owners and are never sent to the AI.</p>
      <ul className="mt-3 flex flex-wrap gap-2">
        <li className="t-small rounded-full bg-surface px-3 py-1 font-semibold">{members.find((p) => p.is_manager)?.display_name} (you)</li>
        {names.map((n, i) => (
          <li key={`${n}-${i}`} className="t-small flex items-center gap-1 rounded-full bg-surface py-1 pl-3 pr-1">
            {n}
            <button
              type="button"
              aria-label={`Remove ${n}`}
              onClick={() => setNames(names.filter((_, j) => j !== i))}
              className="cursor-pointer rounded-full px-1.5 text-muted hover:bg-chip hover:text-ink"
            >
              ×
            </button>
          </li>
        ))}
      </ul>
      <div className="mt-3 flex flex-wrap gap-2">
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && add()}
          placeholder="Add a name"
          aria-label="Team member name"
          className="px-3"
        />
        <Button variant="outline" onClick={add}>
          Add
        </Button>
        <span className="ml-auto flex gap-2">
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button variant="dark" onClick={async () => setError(await onSave(names))}>
            Save team list
          </Button>
        </span>
      </div>
      {error && (
        <p className="t-small mt-2 text-flag" role="status">
          {error}
        </p>
      )}
    </div>
  );
}

/** Step 5 is two screens, one after the other (UX review item 6): organize the notes, then confirm the commitments.
 *  Both stay in this page's state, so nothing typed is lost when the manager goes back. */
function ScreenSteps({
  tab,
  setTab,
  notesStatus,
  commitStatus,
  confirmed,
}: {
  confirmed: boolean;
  tab: 1 | 2;
  setTab: (t: 1 | 2) => void;
  notesStatus: string | null;
  commitStatus: string | null;
}) {
  const tabs = [
    { n: 1 as const, name: "Organize the notes", status: notesStatus, done: Boolean(notesStatus) },
    { n: 2 as const, name: "Confirm the commitments", status: commitStatus, done: confirmed },
  ];
  return (
    <nav aria-label="Screens of this step" className="mb-6 flex flex-col gap-2 sm:flex-row sm:items-stretch">
      {tabs.map((t, i) => {
        const active = tab === t.n;
        return (
          <div key={t.n} className="flex flex-1 items-center gap-2">
            {i > 0 && (
              <span aria-hidden className="hidden text-muted sm:block">
                →
              </span>
            )}
            <button
              type="button"
              aria-current={active ? "step" : undefined}
              onClick={() => setTab(t.n)}
              className={`press flex flex-1 cursor-pointer items-center gap-3 rounded-[10px] px-4 py-3 text-left ${active ? "border-2 border-brand bg-tint/40" : "border border-line bg-soft hover:bg-surface"}`}
            >
              <span
                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-[0.875rem] font-semibold text-white ${t.done ? "bg-brand" : "bg-ink"}`}
                aria-hidden
              >
                {t.done ? <CheckIcon /> : t.n}
              </span>
              <span className="leading-tight">
                <span className="block text-[1.0625rem] font-semibold">{t.name}</span>
                <span className={`t-small font-semibold ${t.done ? "text-action" : t.status ? "text-fall" : "text-muted"}`}>{t.status ?? "Not started"}</span>
              </span>
            </button>
          </div>
        );
      })}
    </nav>
  );
}

/** UX review item 21: ask once, before any button, whether the AI may read the notes; remembered per team in this
 *  browser and changeable at any time. Nothing is sent until the manager presses the button. */
function AiChoice({ teamId, note, ai, self, onSelf }: { teamId: string; note: string; ai: React.ReactNode; self: React.ReactNode; onSelf?: () => unknown }) {
  const key = `envolai.notes-ai.${teamId}`;
  // read after hydration, so the server's HTML and the first client render match (no hydration error)
  const stored = useSyncExternalStore(
    () => () => {},
    () => readLocal(key),
    () => "",
  );
  const [picked, setPicked] = useState<string | null>(null);
  const choice = picked ?? stored;
  const choose = (c: string) => {
    writeLocal(key, c);
    setPicked(c);
  };
  if (choice !== "ai" && choice !== "self")
    return (
      <div className="mt-3 rounded-lg border border-line bg-soft p-4" role="group" aria-label="How to organize the notes">
        <p className="font-semibold">Should the AI organize these notes?</p>
        <p className="t-small mt-1 text-muted">{note}</p>
        <div className="mt-3 flex flex-wrap gap-3">
          <Button variant="outline" onClick={() => choose("ai")}>
            Yes, use AI
          </Button>
          <Button
            variant="secondary"
            onClick={() => {
              choose("self");
              onSelf?.(); // one click: choosing to write it yourself also opens the prefilled plan
            }}
          >
            No, I’ll fill in myself
          </Button>
        </div>
      </div>
    );
  return (
    <div className="mt-3 flex flex-wrap items-center gap-3">
      {choice === "ai" ? ai : self}
      <button type="button" onClick={() => choose(choice === "ai" ? "self" : "ai")} className="t-small min-h-8 cursor-pointer rounded px-2 text-muted underline hover:bg-soft hover:text-ink">
        {choice === "ai" ? "Fill in myself instead" : "Use AI instead"}
      </button>
    </div>
  );
}

function SourceOption({
  checked,
  onSelect,
  title,
  hint,
  icon,
}: {
  checked: boolean;
  onSelect: () => void;
  title: string;
  hint: string;
  icon: React.ReactNode;
}) {
  return (
    <label
      className={`flex flex-1 cursor-pointer items-center gap-4 rounded-[10px] px-5 py-3.5 ${checked ? "border-2 border-brand bg-tint/50" : "border border-line"}`}
    >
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
  // other active cycles with a recorded meeting can take rows from this meeting (SPEC 15.1)
  const otherCycles = (state?.cycles ?? []).filter((c) => !c.selected && c.stage >= 4 && c.focus_items.length);
  const results = useData(api.results);
  const meeting = useData(api.meeting);
  const track = useData(api.track); // after Confirm: the confirmed commitments and review date
  const { run, feedback, pending } = useAction();
  const router = useRouter();
  const cards = (state?.cycle.step ?? 0) >= 1 ? (results?.cards ?? []) : [];
  const [chosenTab, setTab] = useState<1 | 2 | null>(null);
  const [source, setSource] = useState<"type" | "upload">("type");
  const [notes, setNotes] = useState("");
  const [uploadMsg, setUploadMsg] = useState("");
  const [meetingDate, setMeetingDate] = useState("");
  const [reviewDate, setReviewDate] = useState("");
  const [reviewDateAi, setReviewDateAi] = useState(false); // first review date taken from the notes but not stated there
  // where the first review date came from (ENV-02): the manager's pick wins over the notes and the default
  const [reviewSource, setReviewSource] = useState<"manager" | "notes" | "default" | null>(null);
  const [replacing, setReplacing] = useState(false); // Organize notes again: asked first (REORGANIZE_CONFIRM)
  const [pointers, setPointers] = useState<string[] | null>(null); // words that may point to one person (judges)
  // ENV-05: the manager edits the key points; quotes are the team's exact words, so they can only be removed
  const [points, setPoints] = useState<string[]>([]);
  const [quotes, setQuotes] = useState<{ text: string }[]>([]);
  const [rows, setRows] = useState<Row[]>([EMPTY_ROW]);
  const [focus, setFocus] = useState<string[]>([]); // focus items: 1 to 3 of this cycle's items, chosen in the meeting
  const [members, setMembers] = useState<Member[]>([]);
  const [newOwner, setNewOwner] = useState("");
  const [dirty, setDirty] = useState(false);
  const flow = useStep(5);
  useUnsaved(dirty && !flow.readOnly);
  const tab = chosenTab ?? (flow.editing ? 2 : 1); // an edit is about the commitments
  // a new screen starts at its top
  const go = (t: 1 | 2) => {
    setTab(t);
    window.scrollTo({ top: 0 });
  };
  // Cancel on an edit drops what was typed: the confirmed record shows again
  useEffect(() => {
    if (!flow.readOnly) return;
    const id = requestAnimationFrame(() => setDirty(false));
    return () => cancelAnimationFrame(id);
  }, [flow.readOnly]);
  const [editTeam, setEditTeam] = useState(false);
  useEffect(() => {
    api
      .members(teamId)
      .then((r) => setMembers(r.members))
      .catch(() => setMembers([]));
  }, [teamId]);
  useEffect(() => {
    const id = requestAnimationFrame(() => setDirty(false));
    return () => cancelAnimationFrame(id);
  }, [teamId]);
  useEffect(() => {
    const d = meeting?.draft;
    if (!d || dirty || flow.readOnly) return; // a confirmed record is shown from the confirmed rows below
    const id = requestAnimationFrame(() => {
      if (d.notes && !readLocal(NOTES_KEY(teamId))) setNotes(d.notes); // notes typed in this browser are newer
      if (d.meeting_date) setMeetingDate(d.meeting_date);
      if (d.first_review_date) setReviewDate(d.first_review_date);
      setReviewSource(d.first_review_date_source ?? (d.first_review_date_manual ? "manager" : null));
      setPoints(d.extraction?.key_points ?? []);
      setQuotes(d.extraction?.quotes ?? []);
      // model drafts use *_is_suggestion; drafts saved by the manager use *_ai_suggestion
      setReviewDateAi(Boolean(d.first_review_date_is_suggestion ?? d.first_review_date_ai_suggestion));
      if (d.focus_items) setFocus(d.focus_items);
      if (d.commitments)
        setRows(
          d.commitments.map((c) => ({
            item: c.item_id ?? "",
            text: c.text,
            owner: c.owner_member_id ? String(c.owner_member_id) : "",
            due: c.due_date ?? "",
            ai: Boolean(c.is_suggestion ?? c.ai_suggestion),
            dueAi: Boolean(c.due_date_is_suggestion ?? c.due_date_ai_suggestion),
            commitmentId: c.commitment_id ?? undefined,
            cycle: c.cycle_id ?? undefined,
            carriedOver: Boolean(c.carried_over),
          })),
        );
    });
    return () => cancelAnimationFrame(id);
  }, [meeting, dirty, teamId, flow.readOnly]);
  useEffect(() => {
    if (!flow.readOnly || !track) return;
    const id = requestAnimationFrame(() => {
      if (track.next_review_date) setReviewDate(track.next_review_date);
      setFocus(track.focus_items);
      if (meeting?.draft?.meeting_date) setMeetingDate(meeting.draft.meeting_date);
      if (meeting?.draft?.notes && !readLocal(NOTES_KEY(teamId))) setNotes(meeting.draft.notes);
      setReviewDateAi(false);
      setRows(
        track.commitments.map((c) => ({
          item: c.item_id,
          text: c.text,
          owner: String(members.find((p) => p.display_name === c.owner)?.member_id ?? ""),
          due: c.due_date ?? "",
          ai: false,
          dueAi: false,
          commitmentId: c.commitment_id,
        })),
      );
    });
    return () => cancelAnimationFrame(id);
  }, [flow.readOnly, track, members, meeting, teamId]);
  const saveTeam = async (names: string[]) => {
    const r = await api.saveMembers(teamId, names);
    setMembers(r.members);
    if (!r.message) setEditTeam(false);
    return r.message;
  };
  const addOwner = async () => {
    const name = newOwner.trim();
    if (!name) return;
    const existing = members.filter((p) => !p.is_manager).map((p) => p.display_name);
    const error = await saveTeam(existing.includes(name) ? existing : [...existing, name]);
    if (!error) setNewOwner("");
  };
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
    setDirty(true);
    setNotes(v);
    writeLocal(NOTES_KEY(teamId), v);
  };

  const body = () => ({
    meeting_date: meetingOn,
    notes,
    first_review_date: reviewDate || null, // default (meeting date + 30 days) is set by the server
    first_review_date_ai_suggestion: reviewDateAi,
    first_review_date_manual: reviewSource === "manager",
    first_review_date_source: reviewSource,
    focus_items: focus,
    key_points: points.map((k) => k.trim()).filter(Boolean),
    quotes,
    // kept with the draft, so Save draft keeps the AI's suggestions and the edited points
    ...(meeting?.draft?.extraction ? { extraction: { ...meeting.draft.extraction, key_points: points.map((k) => k.trim()).filter(Boolean), quotes } } : {}),
    commitments: rows
      .filter((r) => r.text.trim())
      .map((r) => ({
        item_id: r.item || null,
        text: r.text,
        owner_member_id: r.owner ? Number(r.owner) : null,
        due_date: r.due || null,
        ai_suggestion: Boolean(r.ai),
        due_date_ai_suggestion: Boolean(r.dueAi && r.due),
        ...(r.cycle ? { cycle_id: r.cycle } : {}),
        // the row's id: a brought carry-over keeps it, and Edit reconciles against it (SPEC 15.3)
        ...(r.commitmentId ? { commitment_id: r.commitmentId, carried_over: Boolean(r.carriedOver) } : {}),
      })),
  });
  // Plan check (SPEC 4.11, 5.2; #78): every warning, thresholds included, computed by the back end as the rows change.
  // Warnings only: they never block Confirm. An AI suggestion not accepted yet is not counted.
  // Organize notes: first list the words that may point to one person, then (or straight away) organize
  const organize = () => (meeting?.draft?.extraction ? setReplacing(true) : run("organize_notes", body()).then((r) => r?.ok && setDirty(false)));
  const fillMyself = () =>
    run("fill_meeting_manually", body()).then((r) => {
      if (!r?.ok) return;
      setDirty(false);
      go(2); // straight to the prefilled plan
    });
  const checkThenOrganize = async () => {
    const found = await api.notesPointers(teamId, notes).then((r) => r.pointers).catch(() => []);
    if (found.length) setPointers(found);
    else organize();
  };
  const [warnings, setWarnings] = useState<string[]>([]);
  const [byReview, setByReview] = useState<string | null>(null); // date preview: how many are due by the first review
  // Options for a row's Action field: what the notes gave (the AI draft's commitments for that item and its
  // suggestions), then Gallup ideas for that item. The manager may still type anything.
  // the item's real Q12 result, as the back end formatted it (judges: connect actions to the Q12 results)
  const scoreOf = (item: string) => {
    const c = cards.find((x) => x.item_id === item);
    return c ? `${item} ${c.mean}${c.change ? ` (${c.change})` : ""}` : item;
  };
  // at most two Gallup ideas for an item, best first (the back end keeps that order)
  const ideasFor = (item: string) => (meeting?.action_ideas?.ideas ?? []).filter((d) => d.item_id === item).slice(0, 2);
  // at most two things the notes gave for this item (the AI draft's commitments, then its suggestions)
  const notesFor = (item: string) =>
    [...new Set([
      ...(meeting?.draft?.commitments ?? []).filter((c) => c.item_id === item).map((c) => c.text),
      ...(meeting?.draft?.extraction?.suggestions ?? []),
    ].filter((t) => t.trim()))].slice(0, 2);
  // what does stop Confirm: AI suggestions not accepted or removed yet (rows, due dates, the first review date)
  const pendingCount =
    rows.filter((r) => r.text.trim() && (r.ai || (r.dueAi && r.due))).length + (reviewDateAi && reviewDate ? 1 : 0);
  const planInput = JSON.stringify({ meeting_date: meetingOn, first_review_date: reviewDate || null, commitments: body().commitments });
  const loaded = meeting !== null && meeting !== undefined; // no check on the empty first render (it said "No commitments yet")
  useEffect(() => {
    if (flow.readOnly || !loaded) return;
    let live = true;
    const id = setTimeout(() => {
      api
        .planCheck(teamId, JSON.parse(planInput))
        .then((r) => {
          if (!live) return;
          setWarnings([...new Set(r.warnings.map((w) => w.message))]);
          setByReview(r.by_review ?? null);
        })
        .catch(() => undefined);
    }, 300);
    return () => {
      live = false;
      clearTimeout(id);
    };
  }, [planInput, teamId, flow.readOnly, loaded]);
  const toggleFocus = (id: string) => {
    const next = focus.includes(id) ? focus.filter((x) => x !== id) : focus.length < 3 ? [...focus, id] : focus;
    setDirty(true);
    setFocus(next); // a row whose item is not a focus item keeps it and says so; Confirm asks to link it (SPEC 5.2)
  };
  const filled = rows.filter((r) => r.text.trim()).length;
  const update = (i: number, patch: Partial<Row>) => {
    setDirty(true);
    setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  };

  // Task 03 A4: the back end reads .txt and .pdf (2 MB max); .docx answers UPLOAD_DOCX_PENDING until the team approves
  // python-docx. The text goes into the notes box to check; nothing is saved until "Organize notes".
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

  if (!flow.open) return <LockedStep screen={5} title="Record what the team decided" />;
  // A confirmed record shows the same two parts, read-only (Edit is on the banner)
  const bar = flow.readOnly ? (
    <ActionBar next="Keep the statuses current until the review">
      <ButtonLink href="/track" variant="primary" icon="arrow">
        Go to step 6: Track actions
      </ButtonLink>
    </ActionBar>
  ) : tab === 1 ? (
      <ActionBar label="Screen 1 of 2" next="Then check who does what by when">
        <Button variant="primary" icon="arrow" onClick={() => go(2)}>
          Check the commitments
        </Button>
      </ActionBar>
    ) : (
      <ActionBar
        label="Screen 2 of 2"
        next={
          pendingCount
            ? m("CONFIRM_PENDING").replace("{count}", String(pendingCount))
            : `Saves the plan and schedules the first review${reviewDate ? ` on ${reviewDate}` : ""}`
        }
      >
        <Button
          variant="dark"
          busy={pending === "save_meeting_draft"}
          busyLabel="Saving…"
          onClick={() => run("save_meeting_draft", body()).then((r) => r?.ok && setDirty(false))}
        >
          Save draft
        </Button>
        <Button
          variant="primary"
          icon="arrow"
          busy={pending === "confirm_meeting"}
          busyLabel="Confirming…"
          onClick={() => run("confirm_meeting", body()).then((r) => r?.ok && router.push("/track?confirmed=1"))}
        >
          Confirm meeting record
        </Button>
      </ActionBar>
    );

  return (
    <Page wide bar={bar}>
      <PageHeader step={5} title="Record what the team decided">
        Add the notes, then check who does what by when.
      </PageHeader>
      <div className="mb-6 space-y-3 empty:hidden">
        <StepBanner screen={5} />
        <GoalPath
          goal={state?.goal?.label}
          items={cards}
          focus={focus}
          actions={rows.filter((r) => r.text.trim() && !r.ai).length}
        />
      </div>

      <div>
        <ScreenSteps tab={tab} setTab={go} notesStatus={notes.trim() ? "Notes added" : null} commitStatus={flow.readOnly ? `${filled} confirmed` : filled ? `${filled} to check` : null} confirmed={flow.readOnly} />
        <fieldset disabled={flow.readOnly} className="m-0 min-w-0 space-y-6 border-0 p-0">
          {tab === 1 && (
            <>
              <MeetingQuestions />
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
                    hint="PDF or text file"
                    icon={
                      <svg width="20" height="20" viewBox="0 0 20 20">
                        <path
                          d="M10 13V3.5M6 7l4-4 4 4M3.5 13v3.5h13V13"
                          stroke="currentColor"
                          strokeWidth="1.6"
                          fill="none"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                      </svg>
                    }
                  />
                </div>

                {source === "upload" && (
                  <label className="mt-4 flex cursor-pointer flex-col items-center gap-1 rounded-[10px] border-2 border-dashed border-line bg-soft px-6 py-8 text-center">
                    <span className="font-semibold">Drop a file here or choose one</span>
                    <span className="t-small text-muted">.pdf or .txt, up to 2 MB</span>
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
                  <DateField
                    label="Meeting date"
                    value={meetingOn}
                    onChange={(d) => {
                      setDirty(true);
                      setMeetingDate(d);
                    }}
                    className="text-ink"
                  />
                </div>
                <textarea
                  value={notes}
                  onChange={(e) => typeNotes(e.target.value)}
                  rows={6}
                  placeholder={m("EMPTY_STEP_5")}
                  aria-label="Meeting notes"
                  className="voice mt-3 w-full resize-y bg-[#fcfcfb] p-4 text-[1.0625rem] leading-relaxed"
                />
                {flow.editing ? (
                  <Note>The notes stay with this record. Organize notes is off while you edit, so it cannot replace the commitments.</Note>
                ) : (
                  <AiChoice
                    teamId={teamId}
                    note={`${m("NOTES_AI_NOTE")} ${m("NOTES_SENT_NOTE")}`}
                    ai={
                      <Button variant="outline" busy={pending === "organize_notes"} busyLabel="Organizing…" onClick={checkThenOrganize}>
                        Organize notes with AI
                      </Button>
                    }
                    self={
                      <Button
                        variant="outline"
                        busy={pending === "fill_meeting_manually"}
                        busyLabel="Opening…"
                        onClick={fillMyself}
                      >
                        Fill in the commitments myself
                      </Button>
                    }
                    onSelf={fillMyself}
                  />
                )}
                {pointers && pointers.length > 0 && (
                  <div className="settle mt-3 rounded-lg border border-line bg-soft p-4" role="group" aria-label="Words that may point to one person">
                    <p>{m("POINTERS_FOUND").replace("{words}", pointers.map((w) => `“${w}”`).join(", "))}</p>
                    <div className="mt-3 flex flex-wrap gap-3">
                      <Button
                        variant="outline"
                        busy={pending === "organize_notes"}
                        busyLabel="Organizing…"
                        onClick={() => {
                          setPointers(null);
                          organize();
                        }}
                      >
                        Send anyway
                      </Button>
                      <Button variant="secondary" onClick={() => setPointers(null)}>
                        Edit the notes
                      </Button>
                    </div>
                  </div>
                )}
                {replacing && (
                  <div className="settle mt-3 rounded-lg border border-line bg-soft p-4" role="group" aria-label="Replace the draft">
                    <p>{m("REORGANIZE_CONFIRM")}</p>
                    <div className="mt-3 flex flex-wrap gap-3">
                      <Button
                        variant="outline"
                        busy={pending === "organize_notes"}
                        busyLabel="Organizing…"
                        onClick={() =>
                          run("organize_notes", body()).then((r) => {
                            setReplacing(false);
                            if (r?.ok) setDirty(false);
                          })
                        }
                      >
                        Yes, replace the draft
                      </Button>
                      <Button variant="secondary" onClick={() => setReplacing(false)}>
                        Keep it
                      </Button>
                    </div>
                  </div>
                )}
                {feedback}
              </TaskCard>

              <TaskCard n={2} title="Check what the AI pulled out" status={notes.trim() ? "now" : "todo"}>
                <div className="grid gap-6 md:grid-cols-2">
                  <div>
                    <h3 className="font-semibold">Key points</h3>
                    {meeting?.draft?.extraction ? (
                      <ul className="mt-2 space-y-1.5">
                        {points.map((k, i) => (
                          <li key={i} className="flex items-start gap-2">
                            <textarea
                              value={k}
                              rows={2}
                              onChange={(e) => {
                                setDirty(true);
                                setPoints(points.map((x, j) => (j === i ? e.target.value : x)));
                              }}
                              aria-label={`Key point ${i + 1}`}
                              className="t-small min-h-0 w-full resize-y px-2 py-1"
                            />
                            <button
                              type="button"
                              onClick={() => {
                                setDirty(true);
                                setPoints(points.filter((_, j) => j !== i));
                              }}
                              aria-label={`Remove key point ${i + 1}`}
                              className="t-small mt-1 cursor-pointer text-muted hover:text-ink"
                            >
                              ✕
                            </button>
                          </li>
                        ))}
                        <li>
                          <button
                            type="button"
                            onClick={() => {
                              setDirty(true);
                              setPoints([...points, ""]);
                            }}
                            className="t-small cursor-pointer font-semibold text-action hover:underline"
                          >
                            + Add a key point
                          </button>
                        </li>
                      </ul>
                    ) : (
                      <p className="t-small mt-2 text-muted">After Organize notes.</p>
                    )}
                  </div>
                  <div>
                    <h3 className="font-semibold">
                      What the team said <span className="font-normal text-muted">· word for word</span>
                    </h3>
                    {quotes.length ? (
                      <ul className="t-small mt-2 space-y-1">
                        {quotes.map((q) => (
                          <li key={q.text} className="flex items-start gap-2">
                            <span className="flex-1">“{q.text}”</span>
                            <button
                              type="button"
                              onClick={() => {
                                setDirty(true);
                                setQuotes(quotes.filter((x) => x.text !== q.text));
                              }}
                              aria-label={`Remove quote: ${q.text}`}
                              className="cursor-pointer text-muted hover:text-ink"
                            >
                              ✕
                            </button>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="t-small mt-2 text-muted">After Organize notes. Names become “Team member”.</p>
                    )}
                  </div>
                </div>
                {meeting?.draft?.extraction?.suggestions?.map((s) => (
                  <p key={s} className="t-small mt-2 text-fall">
                    AI suggestion · {s}
                  </p>
                ))}
                {/* SPEC 6.6 step 5: words the model flagged as possible names that were not on the team list */}
                {meeting?.draft?.extraction?.possible_names?.length ? (
                  <p role="status" className="t-small mt-3 rounded-lg bg-fall-bg px-3 py-2 text-ink">
                    {m("NAMES_TO_CHECK").replace("{names}", meeting.draft.extraction.possible_names.join(", "))}
                  </p>
                ) : null}
                <Note>AI draft · edit the key points before you confirm · quotes are the team’s exact words: remove one, don’t reword it</Note>
                {meeting?.draft?.extraction && <Feedback kind="meeting_draft" className="mt-2" onBad={flow.readOnly ? undefined : () => run("organize_notes", body())} badLabel="Organize again" onUndo={() => run("restore_draft", { kind: "meeting_draft" }).then(() => setDirty(false))} />}
              </TaskCard>
            </>
          )}

          {tab === 2 && (
            <TaskCard n={1} title="Check the commitments" status={flow.readOnly ? "done" : "now"}>
              {/* Focus items (SPEC v1.7 0.1): 1 to 3 of this cycle's items the team chose; every commitment links to one */}
              <div className="mb-4 flex flex-wrap items-center gap-2">
                <span className="font-semibold">Items to improve this time</span>
                <span className="t-small text-muted">Choose 1 to 3 (one is usually enough)</span>
                {cards.map((c) => {
                  // SPEC 15.1: an item is a focus item of one active cycle at a time
                  const taken = (state?.cycles ?? []).find((o) => !o.selected && o.focus_items.includes(c.item_id));
                  return taken ? (
                    <span key={c.item_id} className="t-small rounded-full border border-dashed border-line px-3 py-1 text-muted">
                      {c.item_id} {c.label} · focus of cycle {taken.cycle_number}
                    </span>
                  ) : (
                    <button
                      key={c.item_id}
                      type="button"
                      aria-pressed={focus.includes(c.item_id)}
                      onClick={() => toggleFocus(c.item_id)}
                      className={`press t-small cursor-pointer rounded-full border px-3 py-1 font-semibold ${focus.includes(c.item_id) ? "border-ink bg-ink text-white" : "border-line hover:bg-soft"}`}
                    >
                      {focus.includes(c.item_id) && <span aria-hidden>✓ </span>}
                      {c.item_id} {c.label}
                    </button>
                  );
                })}
                {cards.length === 0 && <span className="t-small text-muted">Set a business goal in step 1 first.</span>}
              </div>
              {/* Order on this tab: focus items first, then link each commitment to one of them (SPEC 5.2) */}
              {cards.length > 0 && focus.length === 0 && (
                <p role="status" className="t-small mb-3 rounded-lg bg-fall-bg px-3 py-2 text-ink">
                  First tick 1 to 3 items to improve above. Each commitment then links to one of them.
                </p>
              )}
              {/* UX review item 17: at phone width each commitment is a card (rows stack, each field labelled) */}
              <div className="md:overflow-x-auto">
                <table className="block w-full md:table">
                  <thead className="t-small hidden text-left text-muted md:table-header-group">
                    <tr className="border-b border-line">
                      <th className="pb-2 pr-3 font-normal">Item</th>
                      <th className="pb-2 pr-3 font-normal">Action</th>
                      <th className="pb-2 pr-3 font-normal">Owner</th>
                      <th className="pb-2 pr-3 font-normal">Due</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody className="block space-y-3 md:table-row-group md:space-y-0">
                    {rows.map((r, i) => (
                      <tr key={i} className="block rounded-lg border border-line p-3 md:table-row md:rounded-none md:border-0 md:border-b md:p-0">
                        <td data-label="Item" className="block py-1.5 md:table-cell md:py-3 md:pr-3 before:text-[0.75rem] md:before:hidden before:block before:font-semibold before:uppercase before:tracking-wide before:text-muted before:content-[attr(data-label)]">
                          {r.carriedOver ? (
                            // a brought carry-over keeps its item (SPEC 5.2); it need not be a focus item
                            <span className="px-2 font-semibold" title="Carried over from an earlier cycle">
                              {r.item}
                            </span>
                          ) : (
                            <>
                              {/* only focus items can be chosen; nothing until a focus item is ticked */}
                              <select
                                value={r.cycle ? `${r.cycle}:${r.item}` : focus.includes(r.item) ? r.item : ""}
                                disabled={!focus.length && !otherCycles.length}
                                onChange={(e) => {
                                  const [a, b] = e.target.value.split(":");
                                  update(i, b ? { item: b, cycle: Number(a) } : { item: a, cycle: undefined });
                                }}
                                aria-label={`Item to improve for commitment ${i + 1}`}
                                className="px-2 font-semibold disabled:cursor-not-allowed disabled:opacity-60"
                              >
                                <option value="">{focus.length || otherCycles.length ? "Item…" : "Focus first"}</option>
                                {focus.map((id) => (
                                  <option key={id} value={id}>
                                    {id}
                                  </option>
                                ))}
                                {/* SPEC 15.1: one meeting may cover several cycles; a row can go to another active cycle */}
                                {otherCycles.map((c) => (
                                  <optgroup key={c.cycle_id} label={`For ${c.label} (cycle ${c.cycle_number})`}>
                                    {c.focus_items.map((id) => (
                                      <option key={id} value={`${c.cycle_id}:${id}`}>
                                        {id} · cycle {c.cycle_number}
                                      </option>
                                    ))}
                                  </optgroup>
                                ))}
                              </select>
                              {r.item && !r.cycle && !focus.includes(r.item) && (
                                <p className="t-caption mt-1 text-fall">
                                  AI linked it to {r.item}: tick {r.item} above or choose another
                                </p>
                              )}
                            </>
                          )}
                        </td>
                        <td data-label="Action" className="block w-full py-1.5 md:table-cell md:min-w-[340px] md:py-3 md:pr-3 before:text-[0.75rem] md:before:hidden before:block before:font-semibold before:uppercase before:tracking-wide before:text-muted before:content-[attr(data-label)]">
                          {/* type freely, or pick one of the buttons under it (notes, Gallup ideas); wraps so a whole idea shows */}
                          <textarea
                            value={r.text}
                            readOnly={r.carriedOver}
                            onChange={(e) => update(i, { text: e.target.value })}
                            rows={2}
                            aria-label="Action"
                            placeholder="What will be done · type or pick an idea"
                            className="block w-full resize-none px-3 py-2 font-semibold leading-snug"
                          />
                          {/* judges: make the path from goal to action explicit, where the action is chosen */}
                          {r.item && !r.carriedOver && !r.text.trim() && (
                            <div className="mt-1.5 flex flex-wrap gap-1.5">
                              {/* no ideas asked for yet: the same action as the button below, right where they are used */}
                              {!meeting?.action_ideas && (
                                <button
                                  type="button"
                                  disabled={pending === "suggest_action_ideas"}
                                  onClick={() => run("suggest_action_ideas", { focus_items: focus })}
                                  className="press t-caption cursor-pointer font-semibold text-action hover:underline disabled:cursor-wait disabled:opacity-60"
                                >
                                  {pending === "suggest_action_ideas" ? "Finding ideas…" : "Get 2 ideas from Gallup"}
                                </button>
                              )}
                              {[...notesFor(r.item).map((text) => ({ text, gallup: false })), ...ideasFor(r.item).map((d) => ({ text: d.text, gallup: true }))].filter((o) => !rows.some((x) => x.text.trim() === o.text)).map((o) => (
                                <button
                                  key={o.text}
                                  type="button"
                                  onClick={() => update(i, { text: o.text })}
                                  className="press t-caption cursor-pointer rounded-full border border-line px-2.5 py-1 text-left hover:border-brand hover:bg-tint/40"
                                >
                                  + {o.text}
                                  {o.gallup && <span className="ml-1.5 font-semibold text-muted">Gallup</span>}
                                </button>
                              ))}
                            </div>
                          )}
                          {r.item && !r.carriedOver && r.text.trim() && (
                            <ActionChain goal={state?.goal} card={cards.find((c) => c.item_id === r.item)} item={scoreOf(r.item)} idea={ideasFor(r.item).find((d) => d.text === r.text.trim())} />
                          )}
                          {r.carriedOver && <p className="t-caption mt-1 text-muted">Still open from last cycle · keeps its progress</p>}
                          {r.ai && (
                            <span className="t-caption mt-1.5 flex items-center gap-2">
                              <span className="rounded-full bg-fall-bg px-2 py-0.5 font-semibold text-fall">AI suggestion</span>
                              <button
                                type="button"
                                onClick={() => update(i, { ai: false })}
                                className="cursor-pointer font-semibold text-action hover:underline"
                              >
                                Accept
                              </button>
                              <button
                                type="button"
                                onClick={() => {
                                  setDirty(true);
                                  setRows(rows.filter((_, j) => j !== i));
                                }}
                                className="cursor-pointer text-muted hover:text-ink hover:underline"
                              >
                                Remove
                              </button>
                            </span>
                          )}
                          {r.ai && <p className="t-caption mt-1 text-muted">{m("SUGGESTION_ROW_HINT")}</p>}
                        </td>
                        <td data-label="Owner" className="block py-1.5 md:table-cell md:py-3 md:pr-3 before:text-[0.75rem] md:before:hidden before:block before:font-semibold before:uppercase before:tracking-wide before:text-muted before:content-[attr(data-label)]">
                          {/* owner from the team member list, or none (used only for reminders and the plan check) */}
                          <select
                            value={r.owner}
                            onChange={(e) => update(i, { owner: e.target.value })}
                            aria-label={`Owner for commitment ${i + 1}`}
                            className="w-full px-2 font-semibold md:w-40"
                          >
                            <option value="">No owner</option>
                            {members.map((p) => (
                              <option key={p.member_id} value={String(p.member_id)}>
                                {p.is_manager ? `${p.display_name} (you)` : p.display_name}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td data-label="Due" className="block py-1.5 md:table-cell md:py-3 md:pr-3 before:text-[0.75rem] md:before:hidden before:block before:font-semibold before:uppercase before:tracking-wide before:text-muted before:content-[attr(data-label)]">
                          <DateField
                            label="Due date"
                            value={r.due}
                            min={state?.demo_today}
                            onChange={(d) => update(i, { due: d, dueAi: false })}
                            placeholder="Due date"
                            className="w-full md:w-40"
                          />
                          {r.dueAi && r.due && (
                            <span className="t-caption mt-1.5 flex items-center gap-2">
                              <span className="rounded-full bg-fall-bg px-2 py-0.5 font-semibold text-fall">AI suggestion</span>
                              <button
                                type="button"
                                onClick={() => update(i, { dueAi: false })}
                                className="cursor-pointer font-semibold text-action hover:underline"
                              >
                                Accept
                              </button>
                              <button
                                type="button"
                                onClick={() => update(i, { due: "", dueAi: false })}
                                className="cursor-pointer text-muted hover:text-ink hover:underline"
                              >
                                Remove
                              </button>
                            </span>
                          )}
                        </td>
                        <td className="block pt-1.5 text-right md:table-cell md:py-3">
                          <button
                            type="button"
                            onClick={() => {
                              setDirty(true);
                              setRows(rows.filter((_, j) => j !== i));
                            }}
                            className="t-small cursor-pointer text-muted underline hover:text-ink"
                          >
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
                  onClick={() => {
                    setDirty(true);
                    setRows([...rows, { ...EMPTY_ROW, item: focus.length === 1 ? focus[0] : "" }]);
                  }}
                  className="press min-h-10 cursor-pointer rounded-lg border border-dashed border-[#9a9c99] px-4 hover:bg-soft"
                >
                  + Add a commitment
                </button>
                <Button
                  variant="outline"
                  busy={pending === "suggest_action_ideas"}
                  busyLabel="Finding ideas…"
                  onClick={() => run("suggest_action_ideas", { focus_items: focus })}
                >
                  Find action ideas from Gallup
                </Button>
                <button type="button" onClick={() => setEditTeam(!editTeam)} className="t-small cursor-pointer font-semibold text-action hover:underline">
                  Edit team list
                </button>
                <div className="flex items-center gap-2">
                  <input
                    value={newOwner}
                    onChange={(e) => setNewOwner(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && addOwner()}
                    aria-label="Add commitment owner"
                    placeholder="Add an owner"
                    className="min-h-10 w-36 px-3"
                  />
                  <Button variant="outline" onClick={addOwner}>
                    Add owner
                  </Button>
                </div>
                <div className="ml-auto flex items-center gap-3 font-semibold">
                  First review
                  <DateField
                    label="First review"
                    value={reviewDate}
                    min={state?.demo_today}
                    onChange={(d) => {
                      setDirty(true);
                      setReviewDate(d);
                      setReviewDateAi(false);
                      setReviewSource("manager");
                    }}
                    placeholder="30 days after"
                    className="min-h-11 w-44 font-semibold"
                  />
                  {!reviewDateAi && reviewSource && reviewDate && (
                    <span className="t-caption font-normal text-muted">
                      {{ manager: "Your date", notes: "From the notes", default: "Default: 30 days after the meeting" }[reviewSource]}
                    </span>
                  )}
                  {reviewDateAi && (
                    <span className="t-caption flex items-center gap-2 font-normal">
                      <span className="rounded-full bg-fall-bg px-2 py-0.5 font-semibold text-fall">AI suggestion</span>
                      <button
                        type="button"
                        onClick={() => {
                          setDirty(true);
                          setReviewDateAi(false);
                        }}
                        className="cursor-pointer font-semibold text-action hover:underline"
                      >
                        Accept
                      </button>
                    </span>
                  )}
                </div>
              </div>
              {editTeam && <TeamListEditor members={members} onSave={saveTeam} onClose={() => setEditTeam(false)} />}
              {byReview && !flow.readOnly && <p className="t-small mt-3 text-muted" role="status">{byReview}</p>}
              {warnings.length > 0 && (
                <div className="mt-4 rounded-lg border border-line bg-soft px-4 py-3" role="status">
                  <p className="t-small font-semibold text-muted">{m("PLAN_CHECK_TITLE")}</p>
                  <ul className="t-small mt-1.5 list-disc space-y-1 pl-5">
                    {warnings.map((w) => (
                      <li key={w}>{w}</li>
                    ))}
                  </ul>
                  {meeting?.plan_check_text ? (
                    <div className="t-small mt-3 border-t border-line pt-3">
                      <p className="flex flex-wrap items-center gap-2">
                        <DraftLabel /> {meeting.plan_check_text.message}
                      </p>
                      <ul className="mt-1.5 list-disc space-y-1 pl-5">
                        {meeting.plan_check_text.suggestions.map((t) => (
                          <li key={t}>{t}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                  {!flow.readOnly && (
                    <button
                      type="button"
                      className="t-small mt-2 cursor-pointer font-semibold text-action hover:underline"
                      onClick={async () => {
                        const saved = await run("save_meeting_draft", body());
                        if (saved?.ok) {
                          setDirty(false);
                          await run("explain_plan_check");
                        }
                      }}
                    >
                      {pending === "explain_plan_check" ? "Explaining…" : meeting?.plan_check_text ? "Explain again" : "Explain these and suggest what to do"}
                    </button>
                  )}
                </div>
              )}
              {!!meeting?.action_ideas?.ideas.length && <Note>{m("IDEAS_NOTE")}</Note>}
              <Note>No review date = 30 days after the meeting.</Note>
              {feedback}
            </TaskCard>
          )}
        </fieldset>
      </div>
    </Page>
  );
}

/** The questions to ask the team, from the kit, where the manager is during the meeting (judges: include suggested
 *  questions for managers to ask during meetings). Read-only here; the kit is changed on Plan the meeting. */
function MeetingQuestions() {
  const kit = useData(api.kit);
  const draft = kit?.draft;
  const questions = [
    ...(draft?.questions_to_explore ?? []).map((q) => ({ item: q.item_id, text: q.text })),
    ...(draft?.last_time ?? []).flatMap((r) => (r.follow_up ? [{ item: r.item_id ? String(r.item_id) : null, text: r.follow_up.text }] : [])),
  ];
  if (!questions.length) return null;
  return (
    // folded: the notes are this screen's task; the questions are there when the manager needs them in the meeting
    <details className="rounded-[10px] border border-line bg-surface px-5 py-3">
      <summary className="cursor-pointer font-semibold text-action">
        Questions to ask, from your kit ({questions.length})
      </summary>
      <ul className="mt-3 space-y-2">
        {questions.map((q, i) => (
          <li key={i} className="flex items-start gap-2 border-l-4 border-l-brand pl-3">
            {q.item && <QPill id={q.item} size="sm" />}
            <span className="voice">{q.text}</span>
          </li>
        ))}
      </ul>
    </details>
  );
}

// Goal -> item -> action, with one short reason always shown and the rest folded (judges: the path from goal to
// action). The data has no link between a KPI and a Q12 item, so the goal's part is what the team checks at the review.
function ActionChain({ goal, card, item, idea }: { goal?: { label: string; baseline: string | null } | null; card?: CardRow; item: string; idea?: { why?: string } }) {
  const itemWhy = card
    ? `${card.role === "strength" ? "A strength" : "Room to grow"}: ${splitPercentile(card.percentile_text)[0]} percentile among teams in this company (Synthetic Benchmark)`
    : null;
  const shown = idea?.why ?? itemWhy;
  const more = [
    goal ? `${goal.label} is checked again at the review, to see whether the actions helped.` : null,
    idea?.why ? itemWhy : null,
    card?.goal_context,
  ].filter(Boolean) as string[];
  return (
    <div className="t-caption mt-1 text-muted">
      <p className="flex flex-wrap items-center gap-x-1">
        <span className="font-semibold text-ink">{goal ? `${goal.label}${goal.baseline ? ` ${goal.baseline}` : ""}` : "Goal"}</span>
        <span aria-hidden>→</span>
        <span className="font-semibold text-ink">{item}</span>
        <span aria-hidden>→</span>
        <span>this action</span>
      </p>
      {shown && <p>Why: {shown}</p>}
      {more.length > 0 && (
        <details className="group">
          <summary className="cursor-pointer list-none text-action [&::-webkit-details-marker]:hidden">
            <span className="group-open:hidden">More</span>
            <span className="hidden group-open:inline">Less</span>
          </summary>
          <ul className="mt-0.5 space-y-0.5 border-l-2 border-line pl-2">
            {more.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
