import type { Band } from "@/lib/api";

const BAND_STYLE: Record<string, string> = {
  High: "bg-high-bg text-high",
  Middle: "bg-mid-bg text-mid",
  Low: "bg-low-bg text-low",
};

/** Percentile with its band. Colour never carries meaning alone: the text always shows both. */
export function BandPill({ text, band }: { text: string; band: Band }) {
  return (
    <span className={`t-caption inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-[3px] font-medium ${band ? BAND_STYLE[band] : "bg-fill text-muted"}`}>
      {text}
    </span>
  );
}

export function DeclineBadge() {
  return (
    <span
      className="t-caption inline-flex items-center gap-1 whitespace-nowrap rounded-full bg-low-bg px-2 py-[3px] font-medium text-low"
      title="Down 0.15 or more since the last survey"
    >
      <svg width="7" height="7" viewBox="0 0 8 8" aria-hidden>
        <path d="M4 7L0.5 1.5h7z" fill="currentColor" />
      </svg>
      Decline
    </span>
  );
}

/** A change value; red only when the Decline Indicator flags it. */
export function Change({ value, decline = false, className = "" }: { value: string | null; decline?: boolean; className?: string }) {
  return <span className={`${decline ? "text-low" : ""} ${className}`}>{value ?? "—"}</span>;
}

/** One headline number with its label. Every figure on every screen uses this. */
export function Figure({ label, value, children }: { label: string; value?: React.ReactNode; children?: React.ReactNode }) {
  return (
    <div>
      <div className="t-caption text-muted">{label}</div>
      <div className="t-figure mt-1">{value ?? children}</div>
    </div>
  );
}

export function Panel({ title, aside, children, className = "" }: { title?: string; aside?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <section className={`rounded-[20px] border border-line bg-surface p-6 ${className}`}>
      {(title || aside) && (
        <div className="mb-4 flex items-center gap-3">
          {title && <h2 className="t-headline">{title}</h2>}
          {aside && <div className="ml-auto">{aside}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

export function PageTitle({ title, subtitle, aside }: { title: string; subtitle?: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <div className="mb-6 flex items-end gap-4">
      <div>
        <h1 className="t-display">{title}</h1>
        {subtitle && <p className="mt-1.5 text-muted">{subtitle}</p>}
      </div>
      {aside && <div className="mb-1 ml-auto">{aside}</div>}
    </div>
  );
}

export function Note({ children }: { children: React.ReactNode }) {
  return <p className="t-caption mt-3 text-muted">{children}</p>;
}

export function Empty({ title, children }: { title?: string; children?: React.ReactNode }) {
  return (
    <div className="rounded-[20px] border border-dashed border-black/10 px-8 py-12 text-center">
      {title && <p className="t-headline">{title}</p>}
      {children && <p className="t-small mx-auto mt-1.5 max-w-md text-muted">{children}</p>}
    </div>
  );
}

export function Button({
  children,
  onClick,
  primary = false,
  busy = false,
  type = "button",
}: {
  children: React.ReactNode;
  onClick?: () => void;
  primary?: boolean;
  busy?: boolean;
  type?: "button" | "submit";
}) {
  // Never greyed out (SPEC 5.3.2): a press at the wrong step explains what to do first.
  // While its action runs, the button shows a spinner and useAction ignores further clicks.
  return (
    <button
      type={type}
      onClick={onClick}
      aria-busy={busy}
      className={`press t-small inline-flex items-center gap-2 rounded-full px-5 py-2 font-medium ${
        primary ? "bg-action text-white hover:bg-[#0058b0]" : "bg-fill text-ink hover:bg-black/[0.1]"
      }`}
    >
      {busy && <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent" aria-hidden />}
      {children}
    </button>
  );
}

export const linkButton = "press t-small inline-block rounded-full bg-action px-5 py-2 font-medium text-white hover:bg-[#0058b0]";
