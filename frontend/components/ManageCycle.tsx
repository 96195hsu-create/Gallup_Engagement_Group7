"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useTeam } from "@/lib/team";
import { Button } from "./ui";
import { useAction } from "./useAction";

/** Stop the current cycle from anywhere (docs/USER_GUIDE.md "Ending a cycle"): finish it after a confirmed review, close
 *  it early, or delete it. Each one says what happens and asks once. There is nothing to end before a goal is set. */
export function ManageCycle() {
  const router = useRouter();
  const { state, m, confirmLeave } = useTeam();
  const { run, feedback, pending } = useAction();
  const dialog = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [reason, setReason] = useState("");
  const others = (state?.cycles ?? []).filter((c) => !c.selected);
  const [into, setInto] = useState<number | "">(""); // SPEC 15.1: "" = a new cycle; else another active cycle
  const stage = state?.cycle.stage ?? 0;
  const n = state?.cycle.cycle_number ?? 1;
  const finished = stage === 6;
  useEffect(() => {
    if (open) dialog.current?.showModal();
    else dialog.current?.close();
  }, [open]);
  if (stage === 0) return null;

  const end = async (action: string, body: Record<string, unknown> = {}) => {
    if (!confirmLeave()) return;
    if ((await run(action, body))?.ok) {
      setOpen(false);
      setDeleting(false);
      setReason("");
      setInto("");
      router.push(body.into_cycle_id ? "/" : "/results");
    }
  };

  return (
    <>
      <button type="button" onClick={() => setOpen(true)} className="press t-small min-h-8 cursor-pointer rounded-md border border-line px-3 text-ink hover:bg-soft">
        Close or delete this cycle
      </button>
      <dialog ref={dialog} onClose={() => setOpen(false)} aria-label={`End cycle ${n}`} className="m-auto w-[min(92vw,520px)] rounded-[10px] border border-line bg-surface p-6 text-ink backdrop:bg-black/40">
        <div className="flex items-center">
          <h2 className="t-section">
            {state?.cycle.label} <span className="t-small font-normal text-muted">Cycle {n}</span>
          </h2>
          <button type="button" onClick={() => setOpen(false)} className="press t-small ml-auto min-h-8 cursor-pointer rounded-md px-2 text-muted hover:bg-soft">
            Keep working
          </button>
        </div>

        <section className="mt-4">
          <h3 className="font-semibold">{finished ? "Finish this cycle" : "Close this cycle and start a new one"}</h3>
          <p className="t-small mt-1 text-muted">{m(finished ? "FINISH_CYCLE_CONFIRM" : "CLOSE_CYCLE_CONFIRM")}</p>
          {!finished && others.length > 0 && (
            <label className="mt-3 block">
              <span className="t-small font-semibold">Where do unfinished commitments go?</span>
              <select value={into} onChange={(e) => setInto(e.target.value ? Number(e.target.value) : "")} className="mt-1 min-h-11 w-full px-3">
                <option value="">A new cycle that starts now</option>
                {others.map((c) => (
                  <option key={c.cycle_id} value={c.cycle_id}>
                    {c.label} (cycle {c.cycle_number}), already active
                  </option>
                ))}
              </select>
            </label>
          )}
          {!finished && (
            <label className="mt-3 block">
              <span className="t-small font-semibold">Why are you closing it?</span>
              <input value={reason} maxLength={200} onChange={(e) => setReason(e.target.value)} placeholder="For example: the team changed its priorities" className="mt-1 min-h-11 w-full px-3" />
            </label>
          )}
          <div className="mt-3">
            <Button
              variant="outline"
              busy={pending === "new_focus" || pending === "close_cycle"}
              busyLabel="Closing…"
              onClick={() => (finished ? end("new_focus") : end("close_cycle", into ? { reason, into_cycle_id: into } : { reason }))}
            >
              {finished ? `Finish cycle ${n}` : `Close cycle ${n}`}
            </Button>
          </div>
        </section>

        <section className="mt-6 border-t border-line pt-4">
          <h3 className="font-semibold">Delete this cycle</h3>
          <p className="t-small mt-1 text-muted">{m("DELETE_CYCLE_CONFIRM")}</p>
          <div className="mt-3 flex flex-wrap gap-3">
            {deleting ? (
              <>
                <Button variant="outline" busy={pending === "delete_cycle"} busyLabel="Deleting…" onClick={() => end("delete_cycle")}>
                  Yes, delete cycle {n}
                </Button>
                <Button variant="secondary" onClick={() => setDeleting(false)}>
                  Keep it
                </Button>
              </>
            ) : (
              <Button variant="secondary" onClick={() => setDeleting(true)}>
                Delete cycle {n}
              </Button>
            )}
          </div>
        </section>
        {feedback}
      </dialog>
    </>
  );
}

/** After a cycle ends: where it went, so the empty next cycle does not look like lost work. */
export function CycleClosedNote() {
  const { state } = useTeam();
  const last = state?.last_closed;
  if (!last || (state?.cycle.stage ?? 0) > 1) return null;
  return (
    <p role="status" className="t-small rounded-lg border border-line bg-soft px-4 py-3">
      <span className="font-semibold">{last.label} (cycle {last.cycle_number}) is closed. </span>
      It is kept in{" "}
      <Link href="/history" className="font-semibold text-action underline">
        Decision history
      </Link>
      . This is cycle {state?.cycle.cycle_number}.
    </p>
  );
}
