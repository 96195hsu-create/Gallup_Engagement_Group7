"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { currentScreen, HREF, NAME } from "@/lib/flow";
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

/** Home: every active cycle with its next step, and Start another cycle (SPEC 15.1 Dashboard). */
/** Home: the running cycles when there are several (design 20); with one cycle only its "Start another cycle" button. */
export function CyclesPanel() {
  const router = useRouter();
  const { state } = useTeam();
  const { choose, busy } = useSwitch();
  const { run, pending, feedback } = useAction();
  const cycles = state?.cycles ?? [];
  if (!state) return null;
  const full = cycles.length >= state.max_active_cycles;
  const start = async () => {
    if ((await run("start_cycle"))?.ok) router.push("/results");
  };
  if (cycles.length < 2)
    return full ? null : (
      <Button variant="secondary" busy={pending === "start_cycle"} busyLabel="Starting…" onClick={start}>
        Start another cycle
      </Button>
    );
  return (
    <section aria-label="Active cycles" className="rounded-lg border border-line bg-surface p-4">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="t-section">{`Running cycles · ${cycles.length} of ${state.max_active_cycles}`}</h2>
        {!full && (
          <span className="ml-auto">
            <Button variant="secondary" busy={pending === "start_cycle"} busyLabel="Starting…" onClick={start}>
              Start another cycle
            </Button>
          </span>
        )}
      </div>
      {(
        <ul className="mt-3 divide-y divide-line">
          {cycles.map((c) => {
            const screen = currentScreen(c.stage);
            return (
              <li key={c.cycle_id} className="flex flex-wrap items-center gap-x-3 gap-y-2 py-3">
                <span className="min-w-0 flex-1">
                  <span className="font-semibold">{c.label}</span> <span className="t-small text-muted">Cycle {c.cycle_number}</span>
                  <span className="t-small mt-1 flex flex-wrap items-center gap-1.5 text-muted">
                    {c.focus_items.map((i) => (
                      <QPill key={i} id={i} size="sm" />
                    ))}
                    Next: step {screen} · {NAME[screen]}
                  </span>
                </span>
                {c.selected ? (
                  <Link href={HREF[screen]} className="t-small font-semibold text-action underline">
                    Working on this one · open step {screen}
                  </Link>
                ) : (
                  <Button variant="secondary" busy={busy === c.cycle_id} busyLabel="Switching…" onClick={() => choose(c.cycle_id)}>
                    Switch to this cycle
                  </Button>
                )}
              </li>
            );
          })}
        </ul>
      )}
      <p className="t-small mt-2 text-muted">
        {full
          ? `This team has ${cycles.length} active cycles, the most it can have. Close one before starting another.`
          : "Most teams work on one cycle at a time. Start another only for a different topic."}
      </p>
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
