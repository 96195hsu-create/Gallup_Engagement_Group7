"use client";

import { useEffect, useRef, useState } from "react";

// The browser's own date input follows the operating system's language (e.g. a Chinese or Japanese day/month/year order), so the app uses this
// small English picker instead. Values stay ISO "YYYY-MM-DD"; only the display is English.

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const DAYS = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"];
const POP_W = 264; // calendar width in px

const pad = (n: number) => String(n).padStart(2, "0");
const iso = (y: number, m: number, d: number) => `${y}-${pad(m + 1)}-${pad(d)}`;
function parts(value: string): [number, number, number] | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  return m ? [Number(m[1]), Number(m[2]) - 1, Number(m[3])] : null;
}

/** "2026-10-14" → "Oct 14, 2026" */
export function formatDate(value: string): string {
  const p = parts(value);
  return p ? `${MONTHS[p[1]].slice(0, 3)} ${p[2]}, ${p[0]}` : value;
}

export function DateField({
  value,
  onChange,
  min,
  label,
  placeholder = "Pick a date",
  className = "",
}: {
  value: string;
  onChange: (iso: string) => void;
  min?: string;
  label: string;
  placeholder?: string;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const [view, setView] = useState<[number, number]>([2026, 0]); // set to the right month when the calendar opens
  const [pos, setPos] = useState({ top: 0, left: 0 });
  const ref = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const height = useRef(300);

  /** Below the field, or above it when there is no room; never past the screen edges. */
  const place = () => {
    const r = button.current?.getBoundingClientRect();
    if (!r) return;
    const h = height.current;
    const below = r.bottom + 4 + h <= window.innerHeight - 8;
    setPos({
      top: below ? r.bottom + 4 : Math.max(8, r.top - 4 - h),
      left: Math.min(Math.max(8, r.left), window.innerWidth - POP_W - 8),
    });
  };

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => !ref.current?.contains(e.target as Node) && setOpen(false);
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onDown);
    window.addEventListener("keydown", onKey);
    window.addEventListener("scroll", place, true); // the calendar is fixed to the screen, so it follows the field
    window.addEventListener("resize", place);
    return () => {
      document.removeEventListener("mousedown", onDown);
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("scroll", place, true);
      window.removeEventListener("resize", place);
    };
  }, [open]);

  const [y, m] = view;
  const first = new Date(Date.UTC(y, m, 1)).getUTCDay();
  const days = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  const cells = [...Array(first).fill(null), ...Array.from({ length: days }, (_, i) => i + 1)];
  const shift = (d: number) => setView(([yy, mm]) => (mm + d < 0 ? [yy - 1, 11] : mm + d > 11 ? [yy + 1, 0] : [yy, mm + d]));

  return (
    <div ref={ref} className="relative inline-block">
      <button
        ref={button}
        type="button"
        aria-label={`${label}: ${value ? formatDate(value) : "not set"}`}
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => {
          // Read "now" only on click: Next.js forbids the current time during prerender.
          const now = new Date();
          const p = parts(value) ?? parts(min ?? "") ?? [now.getFullYear(), now.getMonth(), 1];
          setView([p[0], p[1]]);
          const rows = Math.ceil((new Date(Date.UTC(p[0], p[1], 1)).getUTCDay() + new Date(Date.UTC(p[0], p[1] + 1, 0)).getUTCDate()) / 7);
          height.current = 96 + rows * 34;
          place();
          setOpen(!open);
        }}
        className={`press flex min-h-10 cursor-pointer items-center gap-2 rounded-lg border border-line bg-surface px-3 text-left hover:border-muted ${className}`}
      >
        <span className={value ? "" : "text-muted"}>{value ? formatDate(value) : placeholder}</span>
        <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden className="ml-auto shrink-0 text-muted">
          <rect x="2" y="3.5" width="12" height="10.5" rx="1.5" stroke="currentColor" strokeWidth="1.4" fill="none" />
          <path d="M2 6.5h12M5 2v3M11 2v3" stroke="currentColor" strokeWidth="1.4" />
        </svg>
      </button>
      {open && (
        <div
          role="dialog"
          aria-label={label}
          style={{ top: pos.top, left: pos.left, width: POP_W }}
          className="fixed z-50 rounded-[10px] border border-line bg-surface p-3 shadow-lg"
        >
          <div className="mb-2 flex items-center">
            <button type="button" aria-label="Previous month" onClick={() => shift(-1)} className="cursor-pointer rounded-md px-2 py-1 hover:bg-soft">
              ‹
            </button>
            <span className="flex-1 text-center font-semibold">
              {MONTHS[m]} {y}
            </span>
            <button type="button" aria-label="Next month" onClick={() => shift(1)} className="cursor-pointer rounded-md px-2 py-1 hover:bg-soft">
              ›
            </button>
          </div>
          <div className="t-caption grid grid-cols-7 text-center text-muted">
            {DAYS.map((d) => (
              <span key={d} className="py-1">
                {d}
              </span>
            ))}
          </div>
          <div className="grid grid-cols-7 gap-0.5 text-center">
            {cells.map((d, i) => {
              if (d === null) return <span key={`e${i}`} />;
              const day = iso(y, m, d);
              const before = Boolean(min && day < min);
              const chosen = day === value;
              return (
                <button
                  key={day}
                  type="button"
                  onClick={() => {
                    if (before) return; // earlier dates are not allowed here (e.g. the demo date only moves forward)
                    onChange(day);
                    setOpen(false);
                  }}
                  aria-label={formatDate(day)}
                  aria-current={chosen ? "date" : undefined}
                  className={`t-small h-8 rounded-md ${chosen ? "bg-brand font-semibold text-white" : before ? "cursor-default text-muted/50" : "cursor-pointer hover:bg-tint"}`}
                >
                  {d}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
