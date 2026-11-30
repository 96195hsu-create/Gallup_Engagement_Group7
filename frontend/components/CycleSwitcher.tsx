"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { currentScreen, NAME } from "@/lib/flow";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { Button, QPill } from "./ui";
import { useAction } from "./useAction";

/** Switch the cycle every page works on (SPEC 15.1). Switching changes no cycle's state. */
function useSwitch() {
  const { teamId, refresh, confirmLeave } = useTeam();
  const [busy, setBusy] = useState<number | null>(null);
  const choose = async (cycleId: number) => {
    if (!confirmLeave()) return;
    setBusy(cycleId);
    try {
      await api.selectCycle(teamId, cycleId);
      await refresh();
    } finally {
      setBusy(null);
    }
  };
  return { choose, busy };
}

/** Home, on the cycle's own row so the page stays on one screen (user 2026-11-29): each other running cycle with its
 *  next step, one click to switch to it, and Start another cycle (SPEC 15.1 Dashboard). */
export function CyclesPanel() {
  const router = useRouter();
  const { state } = useTeam();
  const { choose, busy } = useSwitch();
  const { run, pending, feedback } = useAction();
  if (!state) return null;
  const others = state.cycles.filter((c) => !c.selected);
  const full = state.cycles.length >= state.max_active_cycles;
  const start = async () => {
    if ((await run("start_cycle"))?.ok) router.push("/results");
  };
  return (
    <section aria-label="Running cycles" className="flex flex-wrap items-center gap-2">
      {others.length > 0 && <span aria-hidden className="t-small font-semibold text-action">Switch to</span>}
      {others.map((c) => (
        <button
          key={c.cycle_id}
          type="button"
          disabled={busy === c.cycle_id}
          onClick={() => choose(c.cycle_id)}
          className="press t-small inline-flex min-h-9 cursor-pointer items-center gap-2 rounded-full border border-line bg-surface px-3 hover:bg-tint"
        >
          <span className="sr-only">Switch to</span>
          <span className="text-muted">Cycle {c.cycle_number}</span>
          <span className="font-semibold">{c.label}</span>
          {c.focus_items.map((i) => (
            <QPill key={i} id={i} size="sm" />
          ))}
          <span className="text-muted">{busy === c.cycle_id ? "Switching…" : `Next: ${NAME[currentScreen(c.stage)]}`}</span>
        </button>
      ))}
      {!full && (
        <Button variant="secondary" busy={pending === "start_cycle"} busyLabel="Starting…" onClick={start}>
          Start another cycle
        </Button>
      )}
      {feedback}
    </section>
  );
}

/** Sidebar: a compact switcher, shown only when the team has more than one active cycle. */
export function CycleSelect() {
  const { state } = useTeam();
  const { choose } = useSwitch();
  const cycles = state?.cycles ?? [];
  if (cycles.length < 2) return null;
  return (
    <label className="t-small mx-3 mb-2 block">
      <span className="text-muted">Working on</span>
      <select
        value={state?.cycle.cycle_id}
        onChange={(e) => choose(Number(e.target.value))}
        className="mt-1 min-h-9 w-full rounded-md border border-line px-2 font-semibold"
      >
        {cycles.map((c) => (
          <option key={c.cycle_id} value={c.cycle_id}>
            {c.label} (cycle {c.cycle_number})
          </option>
        ))}
      </select>
    </label>
  );
}
