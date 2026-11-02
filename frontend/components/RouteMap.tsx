"use client";

import { CheckIcon } from "./ui";

/* Line icons for the parts of a step. One shape per kind of work, used the same way on every page. */
const ICON = {
  goal: <path d="M9 2.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM9 6a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM9 8.5v1" />,
  cards: <path d="M2.5 4h4v10h-4zM7 4h4v10H7zM11.5 4h4v10h-4z" />,
  list: <path d="M3 4.5h2M3 9h2M3 13.5h2M8 4.5h7M8 9h7M8 13.5h7" />,
  history: <path d="M3 9a6 6 0 1 0 1.8-4.3M3 3v3h3M9 5.5V9l2.5 1.5" />,
  calendar: <path d="M3 4.5h12v10H3zM3 8h12M6 2.5v3M12 2.5v3" />,
  mail: <path d="M2.5 4.5h13v9h-13zM2.5 5l6.5 5 6.5-5" />,
  people: <path d="M6.5 8a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM2 15c0-2.5 2-4.5 4.5-4.5S11 12.5 11 15M12 8a2 2 0 1 0 0-4M13 10.5c1.7.4 3 1.9 3 4" />,
  form: <path d="M4 2.5h10v13H4zM6.5 6h5M6.5 9h5M6.5 12h3" />,
  answers: <path d="M3 4h12v7H8l-3 3v-3H3z" />,
  bell: <path d="M5 12V8a4 4 0 0 1 8 0v4l1.5 1.5h-11zM7.5 15.5h3" />,
  evidence: <path d="M3 15V9M9 15V3M15 15v-4M2 15.5h14" />,
  summary: <path d="M5 2.5h6l3 3v10H5zM11 2.5v3h3M7.5 9h4M7.5 12h4" />,
  next: <path d="M3 9h11M10 4.5L14.5 9 10 13.5" />,
};
export type IconName = keyof typeof ICON;

export function Icon({ name, className = "" }: { name: IconName; className?: string }) {
  return (
    <svg aria-hidden width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" className={className}>
      {ICON[name]}
    </svg>
  );
}

export type Part = { id: string; icon: IconName; title: string; state: "done" | "now" | "todo" | "optional" };

const TONE = {
  done: "border-brand bg-tint text-action",
  now: "border-brand bg-surface text-action shadow-[0_0_0_3px_var(--tint)]",
  todo: "border-line bg-surface text-muted",
  optional: "border-dashed border-line bg-surface text-muted",
};

/** The route through a step, under its title: each part in order with done (check), now (green frame), to do (grey) or
 *  optional (dashed). The last part points down to the action bar. A click jumps to the part. `finished`: the step is
 *  read-only, so every part shows done. */
export function RouteMap({ parts, label, finished = false }: { parts: Part[]; label: string; finished?: boolean }) {
  // a finished (read-only) step shows every part as done
  const shown = finished ? parts.map((p) => ({ ...p, state: "done" as const })) : parts;
  return (
    <nav aria-label={label} className="no-print flex flex-wrap items-stretch gap-2 md:flex-nowrap">
      {shown.map((p, i) => (
        <div key={p.id} className="flex min-w-0 basis-[calc(50%-4px)] items-center gap-1.5 md:flex-1 md:basis-0">
          <button
            type="button"
            aria-current={p.state === "now" ? "step" : undefined}
            onClick={() => document.getElementById(p.id)?.scrollIntoView({ behavior: "smooth", block: "start" })}
            className={`press flex min-w-0 flex-1 cursor-pointer items-center gap-2 rounded-lg border-2 px-2.5 py-2 text-left ${TONE[p.state]}`}
          >
            <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${p.state === "done" ? "bg-brand text-white" : "bg-soft"}`}>
              {p.state === "done" ? <CheckIcon /> : <Icon name={p.icon} />}
            </span>
            <span className="t-small font-semibold leading-tight">{p.title}</span>
          </button>
          {i < shown.length - 1 && (
            <svg aria-hidden width="14" height="14" viewBox="0 0 14 14" className="hidden shrink-0 text-muted md:block">
              <path d="M2 7h9M8 3.5L11.5 7 8 10.5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          )}
        </div>
      ))}
    </nav>
  );
}

/** Where the last part of a map points: the action bar at the bottom. */
export function BarAnchor({ id }: { id: string }) {
  return <span id={id} aria-hidden className="block scroll-mt-24" />;
}
