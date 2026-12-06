"use client";

import { useRef, useState } from "react";
import { BizChip } from "@/components/ui";
import type { TeamState } from "@/lib/api";

type Metric = TeamState["metrics"][number];

/** Step 1 goal list (user request 2026-12-06). A native <select> shows every option as the same plain text, so the
 *  change and the suggestion could not be read; this list shows each metric's change as the usual better / worse chip
 *  and the suggested one with a pill. Metrics with no data stay grey and can't be chosen (AGENTS rule 5 exception). */
export function GoalPicker({ metrics, value, onChange, autoFocus }: { metrics: Metric[]; value: string; onChange: (id: string) => void; autoFocus?: boolean }) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const button = useRef<HTMLButtonElement>(null);
  const chosen = metrics.find((m) => m.metric_id === value);
  const usable = metrics.map((m, i) => (m.available ? i : -1)).filter((i) => i >= 0);

  const show = () => {
    setActive(Math.max(0, metrics.findIndex((m) => m.metric_id === value)));
    setOpen(true);
  };
  const pick = (m: Metric) => {
    onChange(m.metric_id);
    setOpen(false);
    button.current?.focus();
  };
  const move = (d: number) => {
    const at = usable.indexOf(active);
    setActive(usable[Math.min(usable.length - 1, Math.max(0, (at < 0 ? -1 : at) + d))] ?? -1);
  };
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "Escape") return setOpen(false);
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!open) return show();
      move(e.key === "ArrowDown" ? 1 : -1);
    }
    if ((e.key === "Enter" || e.key === " ") && open && metrics[active]?.available) {
      e.preventDefault();
      pick(metrics[active]);
    }
  };

  return (
    <div className="relative w-full sm:w-auto" onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setOpen(false)} onKeyDown={onKey}>
      <button
        ref={button}
        type="button"
        autoFocus={autoFocus}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label="Business goal"
        onClick={() => (open ? setOpen(false) : show())}
        className="flex min-h-12 w-full cursor-pointer items-center justify-between gap-3 rounded-lg border-2 border-brand bg-surface px-4 text-left font-semibold sm:min-w-[280px]"
      >
        <span>{chosen?.label ?? "Choose a metric…"}</span>
        <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden className={open ? "rotate-180" : ""}>
          <path d="M2 4l4 4 4-4" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
      {open && (
        <ul role="listbox" aria-label="Business goal" className="absolute left-0 top-14 z-30 grid w-full min-w-[min(30rem,calc(100vw-3rem))] grid-cols-[1fr_auto_auto_auto] gap-x-3 rounded-lg border border-line bg-surface py-1 shadow-lg">
          {metrics.map((m, i) => (
            <li
              key={m.metric_id}
              role="option"
              aria-selected={m.metric_id === value}
              aria-disabled={!m.available}
              tabIndex={-1}
              onMouseEnter={() => m.available && setActive(i)}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => m.available && pick(m)}
              className={`col-span-4 grid grid-cols-subgrid items-center px-4 py-2.5 ${m.available ? "cursor-pointer" : "text-muted"} ${i === active ? "bg-soft" : ""}`}
            >
              <span className={m.metric_id === value ? "font-semibold" : ""}>{m.label}</span>
              {m.available ? (
                <>
                  <span>{m.suggested && <span className="t-small rounded-full bg-brand px-2.5 py-0.5 font-semibold text-white">Suggested</span>}</span>
                  {/* one column each for the chip and the number, so every row lines up (user 2026-12-06) */}
                  <span className="contents [&>span]:contents [&>span>span:last-child:not(:first-child)]:justify-self-end">
                    <BizChip change={m.change} verdict={m.verdict} />
                  </span>
                </>
              ) : (
                <span className="t-small col-span-3">{m.note}</span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
