import Link from "next/link";
import type { Band } from "@/lib/api";

const BAND_STYLE: Record<string, string> = {
  High: "bg-high-bg text-high",
  Middle: "bg-mid-bg text-mid",
  Low: "bg-low-bg text-low",
};

/** Percentile with its band. Colour never carries meaning alone: the text always shows both. */
export function BandPill({ text, band }: { text: string; band: Band }) {
  return (
    <span className={`t-caption inline-flex whitespace-nowrap rounded-full px-2.5 py-0.5 font-semibold ${band ? BAND_STYLE[band] : "bg-page text-muted"}`}>
      {text}
    </span>
  );
}

/** Decline Indicator: always says how much it dropped (design system). `change` is e.g. "−0.17". */
export function DeclineBadge({ change }: { change: string }) {
  return (
    <span className="t-caption inline-flex items-center gap-1 whitespace-nowrap rounded-full bg-low-bg px-2 py-0.5 font-semibold text-low">
      <svg width="8" height="8" viewBox="0 0 8 8" aria-hidden>
        <path d="M4 7L0.5 1.5h7z" fill="var(--low-mark)" />
      </svg>
      Dropped {change.replace("−", "")}
    </span>
  );
}

/** A change value; red only when the Decline Indicator flags it. */
export function Change({ value, decline = false }: { value: string | null; decline?: boolean }) {
  return <span className={decline ? "font-semibold text-low" : ""}>{value ?? "—"}</span>;
}

export function Panel({ title, aside, children, className = "" }: { title?: string; aside?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <section className={`rounded-xl border border-line bg-surface p-6 ${className}`}>
      {(title || aside) && (
        <div className="mb-4 flex flex-wrap items-center gap-3">
          {title && <h2 className="t-panel">{title}</h2>}
          {aside && <div className="ml-auto">{aside}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

/** Folded section, closed by default (ui_reference rule 3). */
export function Fold({ title, hint, children, open = false }: { title: string; hint?: string; children: React.ReactNode; open?: boolean }) {
  return (
    <details open={open} className="rounded-xl border border-line bg-surface">
      <summary className="flex items-center gap-3 px-6 py-4">
        <svg className="chev text-muted transition-transform" width="12" height="12" viewBox="0 0 12 12" aria-hidden>
          <path d="M4 2l4 4-4 4" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span className="t-panel">{title}</span>
        {hint && <span className="t-small ml-auto text-muted">{hint}</span>}
      </summary>
      <div className="border-t border-line px-6 py-5">{children}</div>
    </details>
  );
}

/** "STEP N OF 4", a task title and one sentence saying what to do (ui_reference rule 1). */
export function StepHeader({ step, title, children }: { step?: number; title: string; children?: React.ReactNode }) {
  return (
    <header className="mb-8">
      {step && <p className="t-step">Step {step} of 4</p>}
      <h1 className="t-title mt-1">{title}</h1>
      {children && <p className="mt-2 max-w-[640px] text-muted">{children}</p>}
    </header>
  );
}

/** Sticky bottom bar: what happens next on the left, one primary action on the right (rule 2). */
export function BottomBar({ next, children }: { next: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="sticky bottom-0 z-10 -mx-4 mt-10 border-t border-line bg-surface/95 px-4 py-3 backdrop-blur md:-mx-10 md:px-10">
      <div className="mx-auto flex max-w-[980px] flex-wrap items-center gap-3">
        <p className="t-small mr-auto text-muted">{next}</p>
        {children}
      </div>
    </div>
  );
}

export function Note({ children }: { children: React.ReactNode }) {
  return <p className="t-small mt-3 text-muted">{children}</p>;
}

export function DraftLabel() {
  return <span className="t-caption rounded-full bg-page px-2 py-0.5 text-muted">AI draft</span>;
}

export function Empty({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-line bg-surface px-6 py-10 text-center">
      <p className="t-panel font-normal">{title}</p>
      {children && <div className="t-small mx-auto mt-3 max-w-md text-muted">{children}</div>}
    </div>
  );
}

const BUTTON = {
  primary: "bg-action text-white hover:bg-action-hover min-h-11",
  secondary: "border border-line bg-surface text-ink hover:bg-page min-h-10",
};

export function Button({
  children,
  onClick,
  primary = false,
  busy = false,
  busyLabel,
}: {
  children: React.ReactNode;
  onClick?: () => void;
  primary?: boolean;
  busy?: boolean;
  busyLabel?: string;
}) {
  // Never disabled or greyed (SPEC 5.3.2). While its request runs: spinner + "…ing" label; useAction ignores repeats.
  return (
    <button
      type="button"
      onClick={onClick}
      aria-busy={busy}
      className={`press inline-flex cursor-pointer items-center gap-2 rounded-lg px-4 font-semibold ${primary ? BUTTON.primary : BUTTON.secondary}`}
    >
      {busy && <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent" aria-hidden />}
      {busy && busyLabel ? busyLabel : children}
    </button>
  );
}

export function ButtonLink({ href, children, primary = false }: { href: string; children: React.ReactNode; primary?: boolean }) {
  return (
    <Link href={href} className={`press inline-flex items-center rounded-lg px-4 font-semibold ${primary ? BUTTON.primary : BUTTON.secondary}`}>
      {children}
    </Link>
  );
}

export function CheckIcon({ className = "" }: { className?: string }) {
  return (
    <svg className={className} width="12" height="12" viewBox="0 0 12 12" aria-hidden>
      <path d="M2.5 6.2l2.3 2.3 4.7-5" stroke="currentColor" strokeWidth="1.8" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
