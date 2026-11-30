"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";

/** The cycle's name on each step's header row, first thing above the title, with a visible Rename (user 2026-11-24:
 *  the sidebar and top-bar spots were easy to miss). Enter or Save saves, Esc or Cancel closes; an empty name goes
 *  back to the one code builds (core/cycle_names.py). */
export function CycleName() {
  const { state, teamId, refresh } = useTeam();
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const cycle = state?.cycle;
  if (!cycle) return null;
  const save = async () => {
    if (busy) return;
    setBusy(true);
    const r = await api.renameCycle(teamId, cycle.cycle_id, draft.trim()).catch(() => null);
    setBusy(false);
    if (r) {
      setEditing(false);
      await refresh();
    }
  };
  if (editing)
    return (
      <form
        className="flex flex-wrap items-center gap-1.5"
        onSubmit={(e) => {
          e.preventDefault();
          save();
        }}
      >
        <input
          autoFocus
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => e.key === "Escape" && setEditing(false)}
          maxLength={60}
          placeholder={cycle.label}
          aria-label="Cycle name"
          className="min-h-9! w-72! px-3!"
        />
        <button type="submit" className="press min-h-9 cursor-pointer rounded-lg bg-brand px-3 font-semibold text-white hover:bg-action-hover">
          {busy ? "Saving…" : "Save"}
        </button>
        <button type="button" onClick={() => setEditing(false)} className="min-h-9 cursor-pointer rounded-lg px-2 text-muted hover:text-ink">
          Cancel
        </button>
      </form>
    );
  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-line bg-surface py-0.5 pr-1 pl-3">
      <span className="t-small text-muted">Cycle {cycle.cycle_number}</span>
      <span className="font-semibold">{cycle.label}</span>
      <button
        type="button"
        onClick={() => {
          setDraft(cycle.name ?? "");
          setEditing(true);
        }}
        className="press t-small inline-flex min-h-8 cursor-pointer items-center gap-1 rounded-full px-2.5 font-semibold text-action hover:bg-tint"
      >
        <svg width="13" height="13" viewBox="0 0 16 16" aria-hidden>
          <path d="M11 2.5l2.5 2.5L5.5 13H3v-2.5z" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
        </svg>
        Rename
      </button>
    </span>
  );
}
