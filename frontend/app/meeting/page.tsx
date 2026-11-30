"use client";

import { Feedback } from "@/components/Feedback";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { DateField } from "@/components/DateField";
import { LockedStep, StepBanner, useStep, useUnsaved } from "@/components/flow";
import { ActionBar, ButtonLink, Button, ChevronIcon, DraftLabel, Note, Page, PageHeader, PartTabs, TaskCard } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api, errorText, type Member } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { QuestionRunner } from "@/components/QuestionList";
import { useData } from "@/lib/useData";
import { MEETING_DATE_KEY, NOTES_KEY, readLocal, writeLocal } from "@/lib/local";

interface Row {
  item: string; // one of the focus items
  text: string;
  name?: string; // the action's short name (user request 2026-11-22)
  doneWhen?: string; // what done looks like, if known
  owner: string; // member_id from the team member list, or "" for none
  due: string;
  ai?: boolean; // "AI suggestion": a commitment proposed by the notes extraction, waiting for Accept / Remove
  dueAi?: boolean; // the due date (only) is an AI suggestion; Remove clears the date, not the commitment
  commitmentId?: number; // a brought carry-over keeps its commitment id (SPEC 5.2)
  carriedOver?: boolean; // brought from an earlier cycle; exempt from the focus-item link rule
  cycle?: number; // SPEC 15.1: one meeting for several cycles; the row goes to this other active cycle
}

const EMPTY_ROW: Row = { item: "", text: "", owner: "", due: "" };
/** The default name for an action with none: its first 4 words, each capitalised (as core/dispatch.py _plain_name). */
const SMALL_WORDS = new Set(["a", "an", "the", "for", "to", "of", "in", "on", "at", "with", "and", "or", "by", "each", "every", "our", "their"]);
const plainName = (text: string) => {
  const words = text.replace(/[^\w\s'-]/g, "").split(/\s+/).filter(Boolean).slice(0, 4);
  while (words.length > 1 && SMALL_WORDS.has(words[words.length - 1].toLowerCase())) words.pop(); // not "Thank One Person For"
  return words.map((w) => w[0].toUpperCase() + w.slice(1)).join(" ");
};
const nameOf = (r: Row) => r.name?.trim() || plainName(r.text);
/** Words that tie an action to a Q12 item (the item statements in data/app.db), for the default item of an action
 *  the manager wrote: the item whose words the action uses most. */
const ITEM_WORDS: Record<string, string[]> = {
  Q01: ["expect", "role", "goal", "clear", "process", "priorit", "inform", "summary", "brief", "update", "change"],
  Q02: ["tool", "equipment", "material", "resource", "system", "software", "laptop", "supplies"],
  Q03: ["strength", "do best", "assign", "fit", "talent"],
  Q04: ["thank", "recogni", "praise", "celebrat", "shout", "appreciat", "good work"],
  Q05: ["care", "one-on-one", "1:1", "check in", "check-in", "personal", "wellbeing", "well-being", "as a person"],
  Q06: ["develop", "mentor", "coach", "encourag", "career"],
  Q07: ["opinion", "idea", "input", "feedback", "suggest", "listen", "voice", "ask the team"],
  Q08: ["mission", "purpose", "customer", "impact", "important", "matter"],
  Q09: ["quality", "standard", "peer", "accountab", "handoff", "hand-off", "mistake", "error"],
  Q10: ["friend", "social", "lunch", "bond", "get to know"],
  Q11: ["progress", "talk about", "review", "career conversation"],
  Q12: ["learn", "train", "skill", "course", "grow"],
};
const addDays = (iso: string, days: number) => {
  const d = new Date(`${iso}T00:00:00Z`);
  if (Number.isNaN(d.getTime())) return "";
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
};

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
      {/* a lock and three words; the full sentence on hover (user: fewer grey sentences) */}
      <p className="t-small flex items-center gap-1.5 text-muted" title="Names stay in this app. They are only used to pick owners and are never sent to the AI.">
        <svg width="13" height="13" viewBox="0 0 12 12" aria-hidden>
          <rect x="2" y="5.5" width="8" height="5.5" rx="1" fill="none" stroke="currentColor" strokeWidth="1.3" />
          <path d="M4 5.5V4a2 2 0 0 1 4 0v1.5" fill="none" stroke="currentColor" strokeWidth="1.3" />
        </svg>
        Never sent to the AI
        <span className="sr-only">: names stay in this app and are only used to pick owners.</span>
      </p>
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
  const kit = useData(api.kit); // the step 2 topics, the default items to improve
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
  // "These words may be names": each is replaced with "Team member" everywhere it is kept, or set aside as not a name
  // (user request 2026-11-22); either way it leaves the list, and the draft saves itself after a replace
  const [handled, setHandled] = useState<string[]>([]);
  const [saveSoon, setSaveSoon] = useState(false);
  const [confirmSoon, setConfirmSoon] = useState(false); // "Accept all and confirm": confirm once the accepted rows are in state
  const [nameOpen, setNameOpen] = useState<string | null>(null);
  const [openRow, setOpenRow] = useState<number | null>(null); // the commitment card open for editing
  const [seenRows, setSeenRows] = useState<number[]>([]); // commitments the manager has opened: shown with ✓
  const [ownText, setOwnText] = useState<number[]>([]); // rows where the manager writes the action instead of choosing
  const [ownName, setOwnName] = useState<number[]>([]); // rows where the manager writes the name instead of choosing // the name whose places are shown under the list
  const [focus, setFocus] = useState<string[]>([]); // focus items: 1 to 3 of this cycle's items, chosen in the meeting
  const [members, setMembers] = useState<Member[]>([]);
  const [newOwner, setNewOwner] = useState("");
  const [addingOwner, setAddingOwner] = useState<number | null>(null); // the row whose Owner box takes a new name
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
  // a chat "Go to First review date" button: the date is on the Commitments part, so open it and bring it into view
  const fetched = Boolean(meeting);
  useEffect(() => {
    let timer = 0;
    const open = () => {
      if (!fetched || window.location.hash !== "#part-first-review") return;
      timer = window.setTimeout(() => {
        setTab(2);
        timer = window.setTimeout(() => document.getElementById("part-first-review")?.scrollIntoView({ block: "center" }), 150);
      }, 0);
    };
    open();
    window.addEventListener("hashchange", open);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener("hashchange", open);
    };
  }, [fetched]);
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
      if (d.focus_items?.length) setFocus(d.focus_items); // none in the draft: the step 2 topics below are the default
      if (d.commitments)
        setRows(
          d.commitments.map((c) => ({
            item: c.item_id ?? "",
            text: c.text,
            name: c.name ?? "",
            doneWhen: c.done_when ?? "",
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
          name: c.name ?? "",
          doneWhen: c.done_when ?? "",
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
  // "+ Add a person…" in a row's Owner list (user 2026-11-22: no separate box): adds the name to the team list
  // and makes that person the row's owner
  const addOwner = async (i: number) => {
    const name = newOwner.trim();
    setAddingOwner(null);
    setNewOwner("");
    if (!name) return;
    const existing = members.filter((p) => !p.is_manager).map((p) => p.display_name);
    const r = await api.saveMembers(teamId, existing.includes(name) ? existing : [...existing, name]);
    setMembers(r.members);
    const added = r.members.find((p) => p.display_name === name);
    if (added) update(i, { owner: String(added.member_id) });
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

  const replaceNames = (names: string[]) => {
    const swap = (t: string) => names.reduce((x, n) => x.replace(new RegExp(`\\b${n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`, "g"), "Team member"), t);
    typeNotes(swap(notes));
    setPoints(points.map(swap));
    setQuotes(quotes.map((q) => ({ ...q, text: swap(q.text) })));
    setRows(rows.map((r) => ({ ...r, text: swap(r.text) })));
    setHandled((h) => [...h, ...names]);
    setSaveSoon(true);
  };

  // every place a name is kept, with its sentence, so the manager sees the context before replacing it
  const wordRe = (n: string) => new RegExp(`\\b${n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`);
  const placesOf = (n: string) => {
    const re = wordRe(n);
    const out: { where: string; text: string; at?: number }[] = [];
    let start = 0;
    for (const line of notes.split("\n")) {
      const m = re.exec(line);
      if (m) out.push({ where: "Notes", text: line.trim(), at: start + m.index });
      start += line.length + 1;
    }
    points.forEach((k) => re.test(k) && out.push({ where: "Key point", text: k }));
    quotes.forEach((q) => re.test(q.text) && out.push({ where: "Team’s words", text: q.text }));
    rows.forEach((r) => re.test(r.text) && out.push({ where: "Commitment", text: r.text }));
    return out;
  };
  const showInNotes = (at: number, n: string) => {
    const el = document.getElementById("meeting-notes") as HTMLTextAreaElement | null;
    if (!el) return;
    el.scrollIntoView({ block: "center", behavior: "smooth" });
    el.focus({ preventScroll: true });
    el.setSelectionRange(at, at + n.length);
  };
  const markName = (text: string, n: string) =>
    text.split(new RegExp(`(\\b${n.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b)`)).map((part, i) =>
      i % 2 ? (
        <mark key={i} className="rounded bg-fall-bg px-0.5 font-semibold text-ink">
          {part}
        </mark>
      ) : (
        part
      ),
    );

  // smart defaults (user request 2026-11-22): every decision on a commitment is filled in for the manager to check:
  // the first item to improve, the manager as owner, the first review date as due date. Shown and saved as chosen.
  // The item: the one the action came with (the AI draft, or a Gallup idea for that item); for an action the manager
  // wrote, the item to improve whose words it uses; else the first item to improve. Due: the first review, else 14 days.
  const managerId = members.find((p) => p.is_manager)?.member_id;
  const itemFor = (text: string) => {
    const t = text.trim().toLowerCase();
    const known =
      (meeting?.action_ideas?.ideas ?? []).find((d) => d.text.trim().toLowerCase() === t)?.item_id ??
      (meeting?.draft?.commitments ?? []).find((c) => c.text.trim().toLowerCase() === t)?.item_id;
    if (known) return known;
    const score = (id: string) => (ITEM_WORDS[id] ?? []).filter((w) => t.includes(w)).length;
    const best = [...focus].sort((a, b) => score(b) - score(a))[0];
    return best && score(best) > 0 ? best : focus[0] || "";
  };
  const defaultDue = reviewDate || addDays(meetingOn, 14);
  const filledRow = (r: Row): Row =>
    r.text.trim() || r.name?.trim()
      ? { ...r, item: r.item || itemFor(r.text), owner: r.owner || (managerId ? String(managerId) : ""), due: r.due || defaultDue }
      : r;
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
    ...(meeting?.draft?.extraction
      ? {
          extraction: {
            ...meeting.draft.extraction,
            key_points: points.map((k) => k.trim()).filter(Boolean),
            quotes,
            possible_names: (meeting.draft.extraction.possible_names ?? []).filter((n) => !handled.includes(n)),
          },
        }
      : {}),
    commitments: rows
      .filter((r) => r.text.trim())
      .map(filledRow)
      .map((r) => ({
        item_id: r.item || null,
        text: r.text,
        name: nameOf(r) || null, // a default name, so the manager never has to write one
        done_when: r.doneWhen?.trim() || null,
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
  // after Organize notes, the same click also finds the Gallup ideas for the items to improve, so the Action
  // choices are ready in step 5 without another click (user request 2026-11-22; rule 7: a button was clicked)
  const ideasAfterOrganize = async () => {
    const fresh = await api.meeting(teamId).catch(() => null);
    const ids = (fresh?.draft?.focus_items?.length ? fresh.draft.focus_items : focus).filter((id) => cards.some((c) => c.item_id === id)).slice(0, 3);
    if (ids.length) await run("suggest_action_ideas", { focus_items: ids });
  };
  const organizeNow = () =>
    run("organize_notes", body()).then((r) => {
      setReplacing(false);
      if (!r?.ok) return;
      setDirty(false);
      return ideasAfterOrganize();
    });
  const organize = () => (meeting?.draft?.extraction ? setReplacing(true) : organizeNow());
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
  const cardIds = cards.map((c) => c.item_id).join(",");
  // smart default (user request 2026-11-22): with no items chosen yet, the topics picked for the meeting in step 2
  const kitTopics = kit?.draft?.ticked_items;
  useEffect(() => {
    if (flow.readOnly || dirty || focus.length || !kitTopics?.length) return;
    const ids = kitTopics.filter((t) => cardIds.split(",").includes(t)).slice(0, 3);
    if (!ids.length) return;
    const id = requestAnimationFrame(() => setFocus(ids));
    return () => cancelAnimationFrame(id);
  }, [kitTopics, cardIds, flow.readOnly, dirty, focus.length]);
  const toggleFocus = (id: string) => {
    const next = focus.includes(id) ? focus.filter((x) => x !== id) : focus.length < 3 ? [...focus, id] : focus;
    setDirty(true);
    setFocus(next); // a row whose item is not a focus item keeps it and says so; Confirm asks to link it (SPEC 5.2)
  };
  const filled = rows.filter((r) => r.text.trim()).length;
  // choosing an item, owner or date, or changing the words, accepts an AI suggestion (user: no separate ✓ / Accept all)
  const update = (i: number, patch: Partial<Row>) => {
    setDirty(true);
    setRows(rows.map((r, j) => (j === i ? { ...r, ...patch, ai: false } : r)));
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

  // suggested names arrived: a commitment with no name yet takes the first one (the manager can pick the other)
  const suggestedNames = meeting?.action_names?.names;
  useEffect(() => {
    if (!suggestedNames || flow.readOnly) return;
    const fill = (r: Row) => !r.name?.trim() && Boolean(suggestedNames[r.text.trim()]?.length);
    if (!rows.some(fill)) return; // nothing to name: no change, so the page is not marked as edited
    const id = requestAnimationFrame(() => {
      setRows(rows.map((r) => (fill(r) ? { ...r, name: suggestedNames[r.text.trim()][0] } : r)));
      setDirty(true); // kept as an edit, so a refresh of the draft does not undo the names before Save draft
    });
    return () => cancelAnimationFrame(id);
  }, [suggestedNames, flow.readOnly, rows]);

  // a commitment opened counts as checked once the manager moves on (the ✓ in its circle)
  useEffect(() => {
    if (openRow === null || seenRows.includes(openRow)) return;
    const id = requestAnimationFrame(() => setSeenRows((s) => [...s, openRow]));
    return () => cancelAnimationFrame(id);
  }, [openRow, seenRows]);

  // "Accept all and confirm": the accepted rows are in state now, so confirm with them
  useEffect(() => {
    if (!confirmSoon) return;
    const id = requestAnimationFrame(() => {
      setConfirmSoon(false);
      run("confirm_meeting", body()).then((r) => r?.ok && router.push("/track?confirmed=1"));
    });
    return () => cancelAnimationFrame(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [confirmSoon]);

  // a name replaced: save the draft once the new text is in state, so the name is gone from the saved draft too
  useEffect(() => {
    if (!saveSoon) return;
    const id = requestAnimationFrame(() => {
      setSaveSoon(false);
      run("save_meeting_draft", body()).then((r) => r?.ok && setDirty(false));
    });
    return () => cancelAnimationFrame(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [saveSoon]);

  if (!flow.open) return <LockedStep screen={5} title="Record what the team decided" />;
  // A confirmed record shows the same two parts, read-only (Edit is on the banner)
  const bar = flow.readOnly ? (
    <ActionBar next="Keep the statuses current until the review">
      <ButtonLink href="/track" variant="primary" icon="arrow">
        Go to Track actions
      </ButtonLink>
    </ActionBar>
  ) : tab === 1 ? (
      <ActionBar label="Meeting notes" next="Then check who does what by when">
        <Button variant="primary" icon="arrow" onClick={() => go(2)}>
          Check the commitments
        </Button>
      </ActionBar>
    ) : (
      <ActionBar
        label="Commitments"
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
          onClick={() => {
            if (!pendingCount) {
              run("confirm_meeting", body()).then((r) => r?.ok && router.push("/track?confirmed=1"));
              return;
            }
            // one click for all (user 2026-11-22: not one Accept per row): the label says it accepts them
            setDirty(true);
            setRows(rows.map((r) => ({ ...r, ai: false, dueAi: false })));
            setReviewDateAi(false);
            setConfirmSoon(true);
          }}
        >
          {pendingCount ? `Accept all ${pendingCount} and confirm` : "Confirm meeting record"}
        </Button>
      </ActionBar>
    );

  return (
    <Page wide bar={bar}>
      <PageHeader step={5} title="Record what the team decided" />
      <div className="mb-6 space-y-3 empty:hidden">
        <StepBanner screen={5} />
      </div>

      <div>
        <div className="mb-6">
          <PartTabs
            label="Parts of recording the meeting"
            parts={[
              { name: "Meeting notes", status: notes.trim() ? "Notes added" : "Not started", done: Boolean(notes.trim()) },
              { name: "Commitments", status: flow.readOnly ? `${filled} confirmed` : filled ? `${filled} to check` : "Not started", done: flow.readOnly },
            ]}
            active={tab - 1}
            onSelect={(i: number) => go((i + 1) as 1 | 2)}
          />
        </div>
        <fieldset disabled={flow.readOnly} className="m-0 min-w-0 space-y-6 border-0 p-0">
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
                data-gramm="false"
                data-gramm_editor="false"
                data-enable-grammarly="false"
                  value={notes}
                  onChange={(e) => typeNotes(e.target.value)}
                  rows={6}
                  placeholder={m("EMPTY_STEP_5")}
                  aria-label="Meeting notes"
                  id="meeting-notes"
                  className="voice mt-3 w-full resize-y bg-[#fcfcfb] p-4 leading-relaxed"
                />
                {flow.editing ? (
                  <Note>Organize notes is off while you edit, so the commitments stay as they are.</Note>
                ) : (
                  <>
                  <div className="mt-3 flex flex-wrap items-center gap-3">
                    <Button variant="outline" busy={pending === "organize_notes" || pending === "suggest_action_ideas"} busyLabel="Organizing…" onClick={checkThenOrganize}>
                      Organize notes
                    </Button>
                    <button type="button" disabled={pending === "fill_meeting_manually"} onClick={fillMyself} className="t-small min-h-8 cursor-pointer font-semibold text-action underline">
                      or fill in the commitments myself
                    </button>
                    {/* SPEC 6.4 notes about the AI, as an "i" by the button instead of a line of grey text */}
                    <span className="group relative ml-1 inline-flex">
                      <button type="button" aria-describedby="notes-ai-tip" className="flex h-6 w-6 cursor-help items-center justify-center rounded-full border border-line text-[0.75rem] font-semibold text-muted hover:text-ink">
                        i
                      </button>
                      <span
                        id="notes-ai-tip"
                        role="tooltip"
                        className="t-small pointer-events-none absolute bottom-8 left-0 z-20 hidden w-80 rounded-lg border border-line bg-surface p-3 text-ink shadow-lg group-focus-within:block group-hover:block"
                      >
                        {m("NOTES_AI_NOTE")} {m("NOTES_SENT_NOTE")}
                      </span>
                    </span>
                  </div>
                  </>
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
                        onClick={organizeNow}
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
              {/* the meeting's question list (ticked in step 2): mark each asked, jot the answer, copy into the notes */}
              {!!meeting?.question_list?.some((q) => q.ask) && (
                // a tool for during the meeting, folded to one quiet line so the page's task (notes -> commitments) leads
                <details className="group rounded-[10px] border border-line bg-surface px-5 py-2.5">
                  <summary className="flex cursor-pointer items-center gap-2.5">
                    <ChevronIcon className="transition-transform group-open:rotate-90" />
                    <span className="font-semibold">Questions for the meeting</span>
                    <span className="t-small text-muted">
                      {meeting.question_list.filter((q) => q.ask && q.asked).length} of {meeting.question_list.filter((q) => q.ask).length} asked
                    </span>
                  </summary>
                  <div className="mt-3">
                    <QuestionRunner
                      rows={meeting.question_list}
                      readOnly={flow.readOnly}
                      onSave={(b) => run("save_question_list", b)}
                      onAddToNotes={(text) => typeNotes(notes.trim() ? `${notes.trim()}\n\n${text}` : text)}
                    />
                  </div>
                </details>
              )}

              <TaskCard n={2} title="Check what the AI pulled out" status={notes.trim() ? "now" : "todo"}>
                <div className="grid gap-6 md:grid-cols-2">
                  <div>
                    <h3 className="border-b-2 border-ink pb-1.5 text-[1.0625rem] font-semibold">Key points</h3>
                    {meeting?.draft?.extraction ? (
                      // each point reads as content (a green bar, normal size), and edits in place: the field shows on
                      // hover or focus only (user: the boxes hid the points)
                      <ul className="mt-3 space-y-2">
                        {points.map((k, i) => (
                          <li key={i} className="group flex items-start gap-2 rounded-lg border-l-4 border-l-brand bg-soft/70">
                            <textarea
                data-gramm="false"
                data-gramm_editor="false"
                data-enable-grammarly="false"
                              value={k}
                              rows={Math.max(1, Math.ceil(k.length / 40))}
                              onChange={(e) => {
                                setDirty(true);
                                setPoints(points.map((x, j) => (j === i ? e.target.value : x)));
                              }}
                              aria-label={`Key point ${i + 1}`}
                              className="min-h-0 w-full resize-none rounded-md border-transparent! bg-transparent! [field-sizing:content] px-3 py-2 leading-relaxed shadow-none! hover:border-line! focus:border-action! focus:bg-surface!"
                            />
                            <button
                              type="button"
                              onClick={() => {
                                setDirty(true);
                                setPoints(points.filter((_, j) => j !== i));
                              }}
                              aria-label={`Remove key point ${i + 1}`}
                              className="t-small mr-2 mt-2 cursor-pointer text-muted opacity-0 hover:text-ink focus:opacity-100 group-hover:opacity-100"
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
                    <h3 className="border-b-2 border-ink pb-1.5 text-[1.0625rem] font-semibold">
                      What the team said
                    </h3>
                    {quotes.length ? (
                      // the team's own words as pull quotes (serif, a bar), so they stand apart from the AI's key points
                      <ul className="mt-3 space-y-3">
                        {quotes.map((q) => (
                          <li key={q.text} className="group flex items-start gap-2 border-l-4 border-ink/25 pl-3">
                            {/* the quote may already carry its own quotation marks: show one pair only */}
                            <span className="voice flex-1 text-[1.0625rem] leading-relaxed">“{q.text.trim().replace(/^["“”']+|["“”']+$/g, "")}”</span>
                            <button
                              type="button"
                              onClick={() => {
                                setDirty(true);
                                setQuotes(quotes.filter((x) => x.text !== q.text));
                              }}
                              aria-label={`Remove quote: ${q.text}`}
                              className="cursor-pointer text-muted opacity-0 hover:text-ink focus:opacity-100 group-hover:opacity-100"
                            >
                              ✕
                            </button>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="t-small mt-2 text-muted">After Organize notes.</p>
                    )}
                  </div>
                </div>
                {/* SPEC 6.6 step 5: words that may be names and are not on the team list. Each one: "Replace" puts
                    "Team member" in its place everywhere it is kept (notes, key points, quotes, commitments) and saves;
                    × sets it aside as not a name (user request 2026-11-22) */}
                {(() => {
                  const names = (meeting?.draft?.extraction?.possible_names ?? []).filter((n) => !handled.includes(n));
                  if (!names.length || flow.readOnly) return null;
                  return (
                    <div role="status" className="t-small mt-4 rounded-lg border border-line px-3 py-2.5 text-muted">
                      <p className="flex flex-wrap items-center gap-x-3 gap-y-1">
                        <span>{m("NAMES_TO_CHECK").split("{names}")[0].trim()}</span>
                        <button type="button" onClick={() => replaceNames(names)} className="ml-auto cursor-pointer font-semibold text-action hover:underline">
                          Replace all with “Team member”
                        </button>
                      </p>
                      <ul className="mt-2 flex flex-wrap gap-2">
                        {names.map((n) => (
                          <li key={n} className="inline-flex items-center overflow-hidden rounded-full border border-fall-bar/60 bg-surface">
                            <button
                              type="button"
                              onClick={() => setNameOpen(nameOpen === n ? null : n)}
                              aria-expanded={nameOpen === n}
                              title="Show where it is"
                              className={`cursor-pointer px-2.5 py-0.5 font-semibold text-ink hover:bg-soft ${nameOpen === n ? "bg-fall-bg" : ""}`}
                            >
                              {n} <span className="font-normal text-muted">· {placesOf(n).length}</span>
                            </button>
                            <button
                              type="button"
                              onClick={() => replaceNames([n])}
                              title={`Replace "${n}" with "Team member" everywhere`}
                              className="cursor-pointer border-l border-line px-2 py-0.5 font-semibold text-action hover:bg-tint"
                            >
                              Replace
                            </button>
                            <button
                              type="button"
                              onClick={() => setHandled((h) => [...h, n])}
                              aria-label={`${n} is not a name`}
                              title="Not a name"
                              className="cursor-pointer border-l border-line px-2 py-0.5 text-muted hover:bg-soft hover:text-ink"
                            >
                              ×
                            </button>
                          </li>
                        ))}
                      </ul>
                      {nameOpen && names.includes(nameOpen) && (
                        <ul className="mt-3 space-y-2 border-t border-line pt-3">
                          {placesOf(nameOpen).map((p, i) => (
                            <li key={i} className="flex items-start gap-3">
                              <span className="t-caption mt-0.5 w-24 shrink-0 font-semibold uppercase tracking-wide">{p.where}</span>
                              <span className="flex-1 text-ink">{markName(p.text, nameOpen)}</span>
                              {p.at !== undefined && (
                                <button type="button" onClick={() => showInNotes(p.at!, nameOpen)} className="shrink-0 cursor-pointer font-semibold text-action hover:underline">
                                  Show in notes
                                </button>
                              )}
                            </li>
                          ))}
                          {!placesOf(nameOpen).length && <li>Not in the notes or the draft any more.</li>}
                        </ul>
                      )}
                    </div>
                  );
                })()}
                {/* AI ideas the notes did not agree on: folded to one grey line, labelled once (user: still too loud) */}
                {!!meeting?.draft?.extraction?.suggestions?.length && (
                  <details className="group t-small mt-5 text-muted">
                    <summary className="flex cursor-pointer items-center gap-1.5 hover:text-ink">
                      <ChevronIcon className="transition-transform group-open:rotate-90" />
                      AI suggestions · {meeting.draft.extraction.suggestions.length}
                    </summary>
                    <ul className="mt-1.5 list-disc space-y-1 pl-9">
                      {meeting.draft.extraction.suggestions.map((s) => (
                        <li key={s}>{s}</li>
                      ))}
                    </ul>
                  </details>
                )}
                <p className="mt-4">
                  <DraftLabel />
                </p>
                {meeting?.draft?.extraction && <Feedback kind="meeting_draft" className="mt-2" onBad={flow.readOnly ? undefined : () => run("organize_notes", body())} badLabel="Organize again" onUndo={() => run("restore_draft", { kind: "meeting_draft" }).then(() => setDirty(false))} />}
              </TaskCard>
            </>
          )}

          {tab === 2 && (
            <TaskCard n={1} title="Check the commitments" status={flow.readOnly ? "done" : "now"}>
              {/* Focus items (SPEC v1.7 0.1): 1 to 3 of this cycle's items the team chose; every commitment links to one */}
              <div className="mb-4 flex flex-wrap items-center gap-2">
                <span className="font-semibold">Items to improve this time</span>
                <span className="t-small text-muted">Choose 1 to 3</span>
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
                      // one calm style for all: chosen = light green with a check, not chosen = a plain outline (user: too colourful)
                      className={`press t-small cursor-pointer rounded-full border px-3 py-1 font-semibold ${
                        focus.includes(c.item_id) ? "border-brand bg-tint text-action" : "border-line text-muted hover:bg-soft hover:text-ink"
                      }`}
                    >
                      {focus.includes(c.item_id) && <span aria-hidden>✓ </span>}
                      {c.item_id} {c.label}
                    </button>
                  );
                })}
                {cards.length === 0 && <span className="t-small text-muted">Set a business goal in Read the results first.</span>}
              </div>
              {rows.some((r) => r.ai) && (
                <p className="t-small mb-3 flex flex-wrap items-center gap-x-3 gap-y-1">
                  <span className="flex items-center gap-1.5 font-semibold">
                    <span className="h-3.5 w-1 rounded-full bg-fall-bar" aria-hidden />
                    AI suggestion · {rows.filter((r) => r.ai).length}
                  </span>
                  <span className="text-muted">{m("SUGGESTION_ROW_HINT")}</span>
                </p>
              )}
              {/* one line per commitment (user: calmer, and decide with dropdowns): Item ▾ · the action · Owner ▾ · Due,
                  chosen right on the line; a click on the action opens its words (name, what we'll do, done when).
                  An AI suggestion is a thin amber bar with ✓ and ✕; nothing else is coloured */}
              <ul className="divide-y divide-line rounded-lg border border-line bg-surface">
                {rows.map((raw, i) => {
                  const r = filledRow(raw);
                  const open = openRow === i || (!r.text.trim() && !r.name?.trim());
                  const remove = () => {
                    setDirty(true);
                    setRows(rows.filter((_, j) => j !== i));
                    setOpenRow(null);
                  };
                  const quiet = "min-h-9 rounded-md border-transparent! bg-transparent! px-2 font-semibold shadow-none! hover:bg-soft! focus:border-action! focus:bg-surface!";
                  return (
                    <li
                      key={i}
                      className={`group transition-[background-color,opacity] ${r.ai ? "border-l-4 border-l-fall-bar" : "border-l-4 border-l-transparent"} ${
                        open ? "bg-tint/40 shadow-[inset_0_0_0_1.5px_var(--action)]" : openRow !== null ? "opacity-60 hover:opacity-100" : ""
                      }`}
                    >
                      <div className="flex flex-wrap items-start gap-x-3 gap-y-2 px-3 py-2.5 md:flex-nowrap">
                        {/* where this commitment stands: the one being checked (filled), checked (✓), or still to check */}
                        <span
                          aria-hidden
                          className={`mt-2 flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${
                            open ? "bg-action text-white" : seenRows.includes(i) ? "bg-tint text-action" : "border border-line bg-surface text-muted"
                          }`}
                        >
                          {open ? <span className="h-2 w-2 rounded-full bg-white" /> : seenRows.includes(i) ? "✓" : null}
                        </span>
                        {r.carriedOver ? (
                          // a brought carry-over keeps its item (SPEC 5.2); it need not be a focus item
                          <span className="min-h-9 w-24 shrink-0 px-2 pt-1.5 font-semibold" title="Carried over from an earlier cycle">
                            {r.item}
                          </span>
                        ) : (
                          // any of this cycle's items; linking one makes it an item to improve (up to 3; user request)
                          <select
                            value={r.cycle ? `${r.cycle}:${r.item}` : cards.some((c) => c.item_id === r.item) ? r.item : ""}
                            disabled={!cards.length && !otherCycles.length}
                            onChange={(e) => {
                              const [a, b] = e.target.value.split(":");
                              update(i, b ? { item: b, cycle: Number(a) } : { item: a, cycle: undefined });
                              if (!b && a && !focus.includes(a) && focus.length < 3) setFocus([...focus, a]);
                            }}
                            aria-label={`Item to improve for commitment ${i + 1}`}
                            className={`w-24 shrink-0 ${quiet} ${r.item ? "" : "text-muted"}`}
                          >
                            <option value="">Item</option>
                            {cards.map((c) => (
                              <option key={c.item_id} value={c.item_id}>
                                {c.item_id}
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
                        )}
                        <button
                          type="button"
                          onClick={() => setOpenRow(openRow === i ? null : i)}
                          aria-expanded={open}
                          className="min-w-0 flex-1 basis-60 cursor-pointer rounded-md px-1 py-1 text-left hover:bg-soft"
                        >
                          <span className="block font-semibold leading-snug">{nameOf(r) || "New commitment"}</span>
                          {r.text.trim() && r.text.trim() !== nameOf(r) && <span className="t-small block text-muted">{r.text}</span>}
                          {r.doneWhen?.trim() && <span className="t-caption block text-muted">Done when: {r.doneWhen}</span>}
                          {r.carriedOver && <span className="t-caption block text-muted">Still open from last cycle</span>}
                        </button>
                        {addingOwner === i ? (
                          <input
                            autoFocus
                            value={newOwner}
                            onChange={(e) => setNewOwner(e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === "Enter") addOwner(i);
                              if (e.key === "Escape") {
                                setAddingOwner(null);
                                setNewOwner("");
                              }
                            }}
                            onBlur={() => {
                              // clicking away keeps the list as it was; Enter adds
                              setAddingOwner(null);
                              setNewOwner("");
                            }}
                            aria-label={`New owner for commitment ${i + 1}`}
                            placeholder="Name, then Enter"
                            className="min-h-9 w-36 shrink-0 px-2"
                          />
                        ) : (
                          <select
                            value={r.owner}
                            onChange={(e) => (e.target.value === "__add" ? setAddingOwner(i) : update(i, { owner: e.target.value }))}
                            aria-label={`Owner for commitment ${i + 1}`}
                            className={`w-36 shrink-0 ${quiet} ${r.owner ? "" : "text-muted"}`}
                          >
                            <option value="">Owner</option>
                            {members.map((p) => (
                              <option key={p.member_id} value={String(p.member_id)}>
                                {p.is_manager ? `${p.display_name} (you)` : p.display_name}
                              </option>
                            ))}
                            <option value="__add">+ Add a person…</option>
                          </select>
                        )}
                        <DateField
                          label={`Due date for commitment ${i + 1}`}
                          value={r.due}
                          min={state?.demo_today}
                          onChange={(d) => update(i, { due: d, dueAi: false })}
                          placeholder="Due"
                          className={`w-36 shrink-0 ${quiet} ${r.due ? "" : "text-muted"}`}
                        />
                        <span className="flex shrink-0 items-center pt-1">
                          <button
                            type="button"
                            onClick={remove}
                            aria-label={`Remove: ${r.text}`}
                            title="Remove"
                            className="flex h-8 w-8 cursor-pointer items-center justify-center rounded-md text-muted opacity-0 hover:bg-soft hover:text-ink focus:opacity-100 group-hover:opacity-100"
                          >
                            ✕
                          </button>
                        </span>
                      </div>
                      {open && (
                        <div className="space-y-2 border-t border-action/20 px-4 pt-2.5 pb-2.5 md:pl-[9.75rem]">
                          {r.text.trim() &&
                            (() => {
                              // the name: a default is always there; choose a suggested one or write one
                              const opts = [...new Set([...(suggestedNames?.[r.text.trim()] ?? []), plainName(r.text), ...(r.name?.trim() ? [r.name.trim()] : [])])].filter(Boolean);
                              return !ownName.includes(i) && !r.carriedOver ? (
                                <label className="t-small flex items-center gap-2 text-muted">
                                  <span className="w-20 shrink-0">Name</span>
                                  <select
                                    value={nameOf(r)}
                                    onChange={(e) => {
                                      if (e.target.value === "__own") {
                                        setOwnName((o) => [...o, i]);
                                        return;
                                      }
                                      update(i, { name: e.target.value });
                                    }}
                                    className="min-h-9 flex-1 px-3 font-semibold text-ink"
                                  >
                                    {opts.map((o) => (
                                      <option key={o} value={o}>
                                        {o}
                                      </option>
                                    ))}
                                    <option value="__own">Write my own…</option>
                                  </select>
                                </label>
                              ) : (
                                <label className="t-small flex items-center gap-2 text-muted">
                                  <span className="w-20 shrink-0">Name</span>
                                  <input
                                    value={r.name ?? ""}
                                    readOnly={r.carriedOver}
                                    onChange={(e) => update(i, { name: e.target.value })}
                                    placeholder={plainName(r.text)}
                                    autoFocus={ownName.includes(i)}
                                    className="min-h-9 flex-1 px-3 font-semibold text-ink"
                                  />
                                </label>
                              );
                            })()}
                          {(() => {
                                  // the action: chosen from what the notes gave and the Gallup ideas for the item (user: decide
                                  // by choosing, not typing); "Write my own…" is the way out
                                  const taken = rows.filter((_, j) => j !== i).map((x) => x.text.trim());
                                  const fromNotes = r.item ? notesFor(r.item).filter((t) => !taken.includes(t)) : [];
                                  const fromGallup = r.item ? ideasFor(r.item).map((d) => d.text).filter((t) => !taken.includes(t) && !fromNotes.includes(t)) : [];
                                  const known = [...fromNotes, ...fromGallup];
                                  const choose = (known.length > 0 || Boolean(r.text.trim())) && !ownText.includes(i) && !r.carriedOver;
                                  return (
                              <div className="t-small flex items-start gap-2 text-muted">
                                <span className="w-20 shrink-0 pt-2.5">Action</span>
                                <div className="min-w-0 flex-1 space-y-1.5 text-base text-ink">
                                  {choose ? (
                                    <select
                                      value={r.text}
                                      onChange={(e) => {
                                        if (e.target.value === "__own") {
                                          setOwnText((o) => [...o, i]);
                                          return;
                                        }
                                        // the name follows the chosen action (a suggested one, else the default)
                                        update(i, { text: e.target.value, name: suggestedNames?.[e.target.value.trim()]?.[0] ?? "" });
                                      }}
                                      aria-label="What we'll do"
                                      className="block w-full px-3 py-2"
                                    >
                                      {!r.text.trim() && <option value="">Choose what we&apos;ll do</option>}
                                      {r.text.trim() && !known.includes(r.text.trim()) && <option value={r.text}>{r.text}</option>}
                                      {fromNotes.length > 0 && (
                                        <optgroup label="From the notes">
                                          {fromNotes.map((t) => (
                                            <option key={t} value={t}>
                                              {t}
                                            </option>
                                          ))}
                                        </optgroup>
                                      )}
                                      {fromGallup.length > 0 && (
                                        <optgroup label="Gallup ideas">
                                          {fromGallup.map((t) => (
                                            <option key={t} value={t}>
                                              {t}
                                            </option>
                                          ))}
                                        </optgroup>
                                      )}
                                      <option value="__own">Write my own…</option>
                                    </select>
                                  ) : (
                                    <>
                                      <textarea
                                        data-gramm="false"
                                        data-gramm_editor="false"
                                        data-enable-grammarly="false"
                                        value={r.text}
                                        readOnly={r.carriedOver}
                                        autoFocus={ownText.includes(i)}
                                        onChange={(e) => update(i, { text: e.target.value })}
                                        rows={2}
                                        aria-label="What we'll do"
                                        placeholder="What we'll do"
                                        className="block w-full resize-none px-3 py-2 leading-snug"
                                      />
                                      {/* no ideas yet for this item: one click finds them (the model runs only on a click, rule 7) */}
                                      {r.item && !r.carriedOver && !r.text.trim() && !meeting?.action_ideas && (
                                        <button
                                          type="button"
                                          disabled={pending === "suggest_action_ideas"}
                                          onClick={() => run("suggest_action_ideas", { focus_items: focus.length ? focus : [r.item] })}
                                          className="press t-caption cursor-pointer font-semibold text-action hover:underline disabled:cursor-wait disabled:opacity-60"
                                        >
                                          {pending === "suggest_action_ideas" ? "Finding ideas…" : "Get ideas from Gallup"}
                                        </button>
                                      )}
                                    </>
                                  )}
                                </div>
                              </div>
                            );
                          })()}
                          <label className="t-small flex items-center gap-2 text-muted">
                            <span className="w-20 shrink-0">Done when</span>
                            <input value={r.doneWhen ?? ""} readOnly={r.carriedOver} onChange={(e) => update(i, { doneWhen: e.target.value })} placeholder="optional" className="min-h-9 flex-1 px-3 text-ink" />
                          </label>
                          {/* the goal -> score -> action line is gone (user 2026-11-22: a KPI and a Q12 score read as if linked) */}
                          <div className="flex items-center justify-end gap-3">
                            {r.dueAi && r.due && (
                              <button type="button" onClick={() => update(i, { dueAi: false })} className="t-small cursor-pointer font-semibold text-action hover:underline">
                                ✓ Keep the AI&apos;s due date
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() => {
                                // Done after checking a commitment accepts it, the AI's due date too (user 2026-11-22)
                                if (r.ai || r.dueAi) update(i, { dueAi: false });
                                setOpenRow(null);
                              }}
                              className="t-small press shrink-0 cursor-pointer rounded-md bg-action px-3 py-1.5 font-semibold text-white hover:bg-action-hover"
                            >
                              Done
                            </button>
                          </div>
                        </div>
                      )}
                    </li>
                  );
                })}
              </ul>
              <div className="mt-4 flex flex-wrap items-center gap-4">
                {/* add a commitment by choosing it: the Gallup ideas by item, or a blank one (user: decide by choosing) */}
                {(() => {
                  const ideas = (meeting?.action_ideas?.ideas ?? []).filter((d) => !rows.some((r) => r.text.trim() === d.text.trim()));
                  const items = [...new Set(ideas.map((d) => d.item_id))];
                  const add = (row: Row) => {
                    setDirty(true);
                    const blank = rows.findIndex((r) => !r.text.trim() && !r.name?.trim());
                    setRows(blank >= 0 ? rows.map((r, j) => (j === blank ? { ...r, ...row } : r)) : [...rows, row]);
                    if (row.item && !focus.includes(row.item) && focus.length < 3) setFocus([...focus, row.item]);
                    return blank >= 0 ? blank : rows.length;
                  };
                  return (
                    <select
                      value=""
                      onChange={(e) => {
                        const v = e.target.value;
                        if (v === "__own") {
                          const at = add({ ...EMPTY_ROW });
                          setOwnText((o) => [...o, at]); // stays a text box while the manager writes
                          setOpenRow(at);
                        }
                        else if (v) {
                          const d = ideas[Number(v)];
                          add({ ...EMPTY_ROW, item: d.item_id, text: d.text });
                        }
                      }}
                      aria-label="Add a commitment"
                      className="min-h-10 w-auto max-w-full cursor-pointer rounded-lg border-dashed! border-[#9a9c99]! px-4 font-semibold"
                    >
                      <option value="">+ Add a commitment</option>
                      {items.map((id) => (
                        <optgroup key={id} label={`Gallup ideas · ${id} ${cards.find((c) => c.item_id === id)?.label ?? ""}`}>
                          {ideas.map((d, k) =>
                            d.item_id === id ? (
                              <option key={k} value={k}>
                                {d.text}
                              </option>
                            ) : null,
                          )}
                        </optgroup>
                      ))}
                      <option value="__own">Write my own…</option>
                    </select>
                  );
                })()}
                {/* the ideas normally arrive with Organize notes; this is the way to get them when they did not */}
                {!meeting?.action_ideas?.ideas.length && focus.length > 0 && (
                  <Button variant="outline" busy={pending === "suggest_action_ideas"} busyLabel="Finding ideas…" onClick={() => run("suggest_action_ideas", { focus_items: focus })}>
                    Get ideas from Gallup
                  </Button>
                )}
                <button type="button" onClick={() => setEditTeam(!editTeam)} className="t-small cursor-pointer font-semibold text-action hover:underline">
                  Edit team list
                </button>
                <div id="part-first-review" className="ml-auto flex flex-col items-end gap-2">
                  <div className="flex items-center gap-3 font-semibold">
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
                        {{ manager: "", notes: "From the notes", default: "Default" }[reviewSource]}
                      </span>
                    )}
                  </div>
                  {/* under the date, a little larger, so it is seen before Confirm (user 2026-11-22) */}
                  {/* one Accept for every AI suggestion on this page (user 2026-11-22: having looked, one click accepts all
                      of them: the commitments, their due dates and this date), so Confirm goes through */}
                  {pendingCount > 0 && (
                    <span className="t-small flex items-center gap-2">
                      <span className="rounded-full bg-fall-bg px-3 py-1 font-semibold text-fall">AI suggestion · {pendingCount}</span>
                      <button
                        type="button"
                        onClick={() => {
                          setDirty(true);
                          setRows(rows.map((r) => ({ ...r, ai: false, dueAi: false })));
                          setReviewDateAi(false);
                        }}
                        className="press cursor-pointer rounded-md border border-action px-3 py-1 font-semibold text-action hover:bg-tint"
                      >
                        {pendingCount > 1 ? "Accept all" : "Accept"}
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
              {feedback}
            </TaskCard>
          )}
        </fieldset>
      </div>
    </Page>
  );
}
