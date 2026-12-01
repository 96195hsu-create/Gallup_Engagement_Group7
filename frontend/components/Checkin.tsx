"use client";

import { useState } from "react";
import { DateField, formatDate } from "./DateField";
import { Button, TaskCard } from "./ui";
import { useAction } from "./useAction";
import { api, type CheckinView } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const TIMES = Array.from({ length: 21 }, (_, i) => `${String(8 + Math.floor(i / 2)).padStart(2, "0")}:${i % 2 ? "30" : "00"}`);
const REPEATS: [string, string][] = [
  ["once", "Once"],
  ["weekly", "Every week"],
  ["two_weeks", "Every 2 weeks"],
  ["monthly", "Every month"],
];

// the meeting in three pictures: what everyone does together
const AGENDA = [
  { text: "Look at each promise", icon: "M8 10h18M8 17h18M8 24h12" },
  { text: "Agree where it stands", icon: "M5 18l7 7 17-17" },
  { text: "Did it help?", icon: "M17 29s-11-6.5-11-14a6 6 0 0 1 11-3.5 6 6 0 0 1 11 3.5c0 7.5-11 14-11 14z" },
];

function Choice({ on, onClick, children, disabled }: { on: boolean; onClick: () => void; children: React.ReactNode; disabled?: boolean }) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={on}
      disabled={disabled}
      onClick={onClick}
      className={`press min-h-10 cursor-pointer rounded-full border px-4 font-semibold ${on ? "border-brand bg-tint text-action" : "border-line bg-surface hover:bg-soft"}`}
    >
      {children}
    </button>
  );
}

/** The calendar file and the manager's own email, with the text written. */
function openInvite(teamId: string, v: { subject: string; body: string }) {
  const a = document.createElement("a");
  a.href = `/api/teams/${teamId}/checkin.ics`;
  a.download = "";
  a.click();
  window.location.href = `mailto:?subject=${encodeURIComponent(v.subject)}&body=${encodeURIComponent(v.body)}`;
}

/** Meet first (user 2026-11-30, OPEN_ITEMS #108): the team agrees together where each promise stands. Pick, then
 *  "Invite the team" opens the manager's email with the text written and downloads the calendar file; the app sends
 *  nothing. A repeating meeting runs until the review. */
export function CheckinCard({ n, readOnly = false }: { n: number; readOnly?: boolean }) {
  const { teamId, state } = useTeam();
  const view = useData(api.checkin);
  const { run, feedback, pending } = useAction();
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<Partial<CheckinView["defaults"]>>({});
  if (!view) return null;
  const planned = view.planned;
  if (!planned && readOnly) return null;
  const d = { ...view.defaults, ...(planned ? { meeting_date: planned.meeting_date, start_time: planned.start_time, length_min: planned.length_min, place: planned.place, repeats: planned.repeats } : {}), ...draft };
  const set = (patch: Partial<CheckinView["defaults"]>) => setDraft({ ...draft, ...patch });
  const open = (v: { subject: string; body: string }) => openInvite(teamId, v);
  const invite = async () => {
    const r = await run("plan_checkin", d);
    if (!r?.ok) return;
    setEditing(false);
    setDraft({});
    const v = await api.checkin(teamId).catch(() => null);
    if (v?.planned) open(v.planned);
  };
  const often = REPEATS.find(([k]) => k === planned?.repeats)?.[1];
  return (
    <TaskCard n={n} id="part-checkin" title="Meet with the team" status={planned ? "done" : "todo"}>
      <ol className="grid gap-3 sm:grid-cols-3">
        {AGENDA.map((a, i) => (
          <li key={a.text} className="flex items-center gap-3 rounded-lg bg-soft px-4 py-2.5 font-semibold">
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-tint text-action">
              <svg width="20" height="20" viewBox="0 0 34 34" aria-hidden fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d={a.icon} /></svg>
            </span>
            <span className="sr-only">{i + 1}.</span>
            {a.text}
          </li>
        ))}
      </ol>
      {planned && !editing ? (
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <span className="rounded-lg bg-tint px-4 py-2 text-[1.125rem] font-bold text-action">
            {formatDate(planned.meeting_date)} · {planned.start_time} · {planned.length_min} min
          </span>
          {planned.repeats !== "once" && <span className="rounded-full bg-chip px-3 py-1 font-semibold">{often}</span>}
          {planned.place && <span>{planned.place}</span>}
          {!readOnly && (
            <span className="ml-auto flex flex-wrap gap-2">
              <Button variant="secondary" onClick={() => setEditing(true)}>Change</Button>
              <Button variant="outline" onClick={() => open(planned)}>Invite again</Button>
            </span>
          )}
        </div>
      ) : (
        <div className="mt-4 space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <DateField label="Meeting date" value={d.meeting_date} min={state?.demo_today} onChange={(v) => set({ meeting_date: v })} className="min-h-11" />
            <select aria-label="Start time" value={d.start_time} onChange={(e) => set({ start_time: e.target.value })} className="min-h-11 px-3 font-semibold">
              {(TIMES.includes(d.start_time) ? TIMES : [...TIMES, d.start_time].sort()).map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
            <span className="flex gap-2" role="radiogroup" aria-label="Length">
              {view.lengths.map((x) => <Choice key={x} on={d.length_min === x} onClick={() => set({ length_min: x })}>{x} min</Choice>)}
            </span>
            <input value={d.place} onChange={(e) => set({ place: e.target.value })} placeholder="Room or video link" aria-label="Place" className="min-h-11 min-w-[180px] flex-1 px-3" />
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <span className="flex flex-wrap gap-2" role="radiogroup" aria-label="How often">
              {REPEATS.map(([k, label]) => <Choice key={k} on={d.repeats === k} onClick={() => set({ repeats: k })}>{label}</Choice>)}
            </span>
            {d.repeats !== "once" && view.review_date && <span>until the review on {formatDate(view.review_date)}</span>}
            <span className="ml-auto flex gap-2">
              {planned && <Button variant="secondary" onClick={() => { setEditing(false); setDraft({}); }}>Cancel</Button>}
              <Button variant="outline" busy={pending === "plan_checkin"} busyLabel="Opening…" onClick={invite}>Invite the team</Button>
            </span>
          </div>
        </div>
      )}
      {feedback}
    </TaskCard>
  );
}
