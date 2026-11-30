import Link from "next/link";
import { CycleName } from "./CycleName";
import { useTeam } from "@/lib/team";
import { changeKind, unsigned, type ChangeKind } from "@/lib/format";

/* ------------------------------------------------------------------ cards */

/** White card, radius 10, hairline border. `current` = the task to do now (2 px green border, soft halo). */
export function Card({ children, className = "", current = false, id }: { children: React.ReactNode; className?: string; current?: boolean; id?: string }) {
  return (
    <section
      id={id}
      className={`rounded-[10px] bg-surface ${current ? "border-2 border-brand shadow-[0_0_0_4px_var(--tint)]" : "border border-line"} ${className}`}
    >
      {children}
    </section>
  );
}

export function Panel({ title, aside, children, className = "" }: { title?: React.ReactNode; aside?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <Card className={`p-6 ${className}`}>
      {(title || aside) && (
        <div className="mb-4 flex flex-wrap items-center gap-3">
          {title && <h2 className="t-section">{title}</h2>}
          {aside && <div className="ml-auto">{aside}</div>}
        </div>
      )}
      {children}
    </Card>
  );
}

/** "You are here" shown without words (user request 2026-11-17): a green dot with a soft pulse (still when the user
 *  asks for reduced motion). Screen readers hear the label. */
export function NowDot({ label = "Current", light = false }: { label?: string; light?: boolean }) {
  return (
    <span className="relative inline-flex h-2.5 w-2.5 shrink-0" role="img" aria-label={label}>
      <span className={`absolute inset-0 rounded-full opacity-60 motion-safe:animate-ping ${light ? "bg-white" : "bg-brand"}`} />
      <span className={`relative h-2.5 w-2.5 rounded-full ${light ? "bg-white" : "bg-brand"}`} />
    </span>
  );
}

/** Numbered task inside a workflow page. State is shown without words: the task to do now has a green frame and a
 *  green number with a halo; a done task has a green check and a quieter title; a later one a grey number. */
export function TaskCard({
  n,
  title,
  status = "todo",
  aside,
  id,
  children,
}: {
  n: number;
  title: React.ReactNode;
  status?: "todo" | "now" | "done";
  aside?: React.ReactNode;
  id?: string;
  children: React.ReactNode;
}) {
  return (
    <Card current={status === "now"} id={id} className="scroll-mt-24 p-6">
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <span
          className={`t-small flex h-7 w-7 shrink-0 items-center justify-center rounded-full font-semibold text-white ${
            status === "done" ? "bg-brand" : status === "now" ? "bg-brand ring-4 ring-tint" : "border-2 border-muted/50 bg-surface"
          }`}
          aria-hidden
          data-n={n}
        >
          {/* no number (user 2026-11-22: numbers only on the four phases): ✓ when done, a dot when current */}
          {status === "done" ? <CheckIcon /> : status === "now" ? <span className="h-2.5 w-2.5 rounded-full bg-white" /> : null}
        </span>
        <h2 className={`t-section ${status === "done" ? "text-muted" : ""}`}>
          {title}
          <span className="sr-only">{status === "now" ? " (current task)" : status === "done" ? " (done)" : ""}</span>
        </h2>
        {status === "now" && <NowDot label="Current task" />}
        {aside && <div className="ml-auto flex items-center gap-3">{aside}</div>}
      </div>
      {children}
    </Card>
  );
}

/** The parts of one step that are separate screens (steps 2 and 5), the same look on both: "Part n of m", the name and
 *  an optional status line; a done part shows a check. Only the chosen part shows below. */
export function PartTabs({
  parts,
  active,
  onSelect,
  label,
}: {
  parts: { name: string; status?: string | null; done?: boolean }[];
  active: number;
  onSelect: (i: number) => void;
  label: string;
}) {
  return (
    <div className={`grid gap-3 ${parts.length === 3 ? "md:grid-cols-3" : "md:grid-cols-2"}`} role="tablist" aria-label={label}>
      {parts.map((p, i) => {
        const on = i === active;
        return (
          <button
            key={p.name}
            type="button"
            role="tab"
            aria-selected={on}
            onClick={() => onSelect(i)}
            className={`press flex cursor-pointer items-center gap-3 rounded-[10px] px-4 py-3 text-left ${on ? "border-2 border-brand bg-surface" : "border border-line bg-soft hover:bg-surface"}`}
          >
            <span
              className={`t-small flex h-8 w-8 shrink-0 items-center justify-center rounded-full font-semibold ${p.done ? "bg-brand text-white" : on ? "bg-action text-white" : "border-2 border-muted/50"}`}
              aria-hidden
            >
              {/* numbers only on the four phases (user 2026-11-22): ✓ when done, a dot on the open part */}
              {p.done ? <CheckIcon size={14} /> : on ? <span className="h-2.5 w-2.5 rounded-full bg-white" /> : null}
            </span>
            <span className="leading-tight">
              <span className="t-panel block">{p.name}</span>
              {p.status && <span className={`t-small font-semibold ${p.done ? "text-action" : "text-muted"}`}>{p.status}</span>}
            </span>
          </button>
        );
      })}
    </div>
  );
}

/** Folded secondary content, closed by default. */
export function Fold({ title, hint, children, open = false, id }: { title: React.ReactNode; hint?: React.ReactNode; children: React.ReactNode; open?: boolean; id?: string }) {
  return (
    <details open={open} id={id} className="rounded-[10px] border border-line bg-surface">
      <summary className="flex items-center gap-3 px-6 py-4">
        <ChevronIcon />
        <span className="t-panel text-action">{title}</span>
        {hint && <span className="t-small ml-auto text-muted">{hint}</span>}
      </summary>
      <div className="border-t border-line px-6 py-5">{children}</div>
    </details>
  );
}

/* ------------------------------------------------------------------ page frame */

const PHASE_OF_STEP: Record<number, string> = { 1: "Learn", 2: "Meet", 3: "Meet", 4: "Meet", 5: "Commit", 6: "Fulfill", 7: "Fulfill" };
// one set of words on every page: numbers only on the four phases (user 2026-11-22); the page names its phase
export const STEP_MINUTES: Record<number, number> = { 1: 5, 2: 10, 3: 3, 4: 3, 5: 15, 6: 2, 7: 15 };
const OPTIONAL_STEPS = new Set([3, 4]);

export function StepPill({ step }: { step: number }) {
  const phase = PHASE_OF_STEP[step];
  return (
    <span className="t-small inline-flex flex-wrap items-center gap-x-2 rounded-full bg-tint px-3 py-1 font-semibold text-action">
      <span>
        {phase}
        {OPTIONAL_STEPS.has(step) ? " · optional" : ""}
      </span>
      <span className="font-normal text-muted">about {STEP_MINUTES[step]} min</span>
    </span>
  );
}

/** Green "Phase · about N min" pill, a bold title and one sentence. */
export function PageHeader({
  step,
  title,
  children,
  aside,
  pills,
}: {
  step?: number;
  title: string;
  children?: React.ReactNode;
  aside?: React.ReactNode;
  pills?: React.ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-wrap items-end gap-4">
      <div className="min-w-0 flex-1">
        {(step || pills) && (
          <div className="mb-3 flex flex-wrap items-center gap-2">
            {step && <CycleName />}
            {step && <StepPill step={step} />}
            {pills}
          </div>
        )}
        <h1 className="t-title">{title}</h1>
        {children && <p className="mt-2 max-w-[720px] text-[1.0625rem] text-muted">{children}</p>}
      </div>
      {aside}
    </header>
  );
}

/** Page column. Workflow pages pass `bar` (an ActionBar), which spans the whole content area at the bottom. */
export function Page({ children, bar, wide = false }: { children: React.ReactNode; bar?: React.ReactNode; wide?: boolean }) {
  return (
    <>
      <div className={`mx-auto w-full flex-1 space-y-6 pb-12 ${wide ? "max-w-[1040px]" : "max-w-[920px]"}`}>{children}</div>
      {bar}
    </>
  );
}

/** Fixed charcoal bar: "Next step" + one sentence on the left, one large green button on the right. */
export function ActionBar({ next, label = "Next step", children }: { next: React.ReactNode; label?: string; children: React.ReactNode }) {
  return (
    <div className="no-print sticky bottom-0 z-10 -mx-4 bg-bar px-4 py-3 text-white md:-mx-6 md:px-6 2xl:-mx-10 2xl:px-10 2xl:py-4">
      <div className="mx-auto flex max-w-[920px] flex-wrap items-center gap-3">
        <div className="mr-auto">
          <p className="t-small text-white/70">{label}</p>
          <p className="font-semibold">{next}</p>
        </div>
        {children}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ buttons (rule L) */

type Variant = "primary" | "outline" | "secondary" | "dark";

const VARIANT: Record<Variant, string> = {
  // exactly one per screen: the forward action in the action bar
  primary: "bg-brand text-white hover:bg-action-hover min-h-11 px-5 text-[1.0625rem] font-bold",
  // recommended action inside a card
  outline: "border border-action bg-surface text-action hover:bg-tint min-h-10 px-4 font-semibold",
  secondary: "border border-line bg-surface text-ink hover:bg-soft min-h-10 px-4",
  // secondary inside the charcoal bar
  dark: "border border-white/30 bg-transparent text-white hover:bg-white/10 min-h-12 px-5",
};

export function Button({
  children,
  onClick,
  variant = "secondary",
  icon,
  busy = false,
  busyLabel,
  type = "button",
}: {
  children: React.ReactNode;
  onClick?: () => void;
  variant?: Variant;
  icon?: "arrow" | "check";
  busy?: boolean;
  busyLabel?: string;
  type?: "button" | "submit";
}) {
  // Never disabled or greyed (SPEC 5.3.2). While its request runs: spinner + "…ing" label; useAction ignores repeats.
  return (
    <button type={type} onClick={onClick} aria-busy={busy} className={`press inline-flex cursor-pointer items-center gap-2 rounded-lg ${VARIANT[variant]}`}>
      {busy && <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent" aria-hidden />}
      {busy && busyLabel ? busyLabel : children}
      {!busy && icon === "arrow" && <ArrowIcon />}
      {!busy && icon === "check" && <CheckIcon size={16} />}
    </button>
  );
}

export function ButtonLink({ href, children, variant = "secondary", icon }: { href: string; children: React.ReactNode; variant?: Variant; icon?: "arrow" }) {
  const { confirmLeave } = useTeam(); // unsaved edits on this page: ask before leaving
  return (
    <Link href={href} onClick={(e) => !confirmLeave() && e.preventDefault()} className={`press inline-flex items-center gap-2 rounded-lg ${VARIANT[variant]}`}>
      {children}
      {icon === "arrow" && <ArrowIcon />}
    </Link>
  );
}

export function TextLink({ href, children }: { href: string; children: React.ReactNode }) {
  const { confirmLeave } = useTeam();
  return (
    <Link href={href} onClick={(e) => !confirmLeave() && e.preventDefault()} className="font-semibold text-action underline underline-offset-2 hover:text-action-hover">
      {children}
    </Link>
  );
}

/* ------------------------------------------------------------------ change and items */

/* Traffic lights (user request 2026-11-17): green up, amber no change, red down; a decline flag is solid red. The
   shades are picked for contrast, not to match real traffic lights. */
const KIND_STYLE: Record<ChangeKind, string> = {
  rise: "bg-rise-bg text-rise",
  fall: "bg-flag-bg text-flag",
  flag: "bg-flag-bar text-white",
  none: "bg-fall-bg text-fall",
};
export const KIND_BAR: Record<ChangeKind, string> = {
  rise: "var(--rise-bar)",
  fall: "var(--drop-bar)",
  flag: "var(--flag-bar)",
  none: "var(--fall-bar)",
};

/** Arrow + absolute value on a tinted background. Colour is never the only signal. */
export function ChangeChip({ change, decline = false, large = false }: { change: string | null | undefined; decline?: boolean; large?: boolean }) {
  const kind = changeKind(change, decline);
  if (kind === "none" && (!change || change === "—")) return <span className="t-small text-muted">—</span>;
  const label = kind === "none" ? "no change" : `${kind === "rise" ? "rose" : "fell"} ${unsigned(change!)}${kind === "flag" ? ", decline flag" : ""}`;
  return (
    <span
      aria-label={label}
      className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2 py-0.5 font-semibold ${large ? "text-[1.0625rem]" : "t-small"} ${KIND_STYLE[kind]}`}
    >
      <span aria-hidden>{kind === "rise" ? "▲" : kind === "none" ? "■" : "▼"}</span>
      {kind === "none" ? "no change" : unsigned(change!)}
    </span>
  );
}

/** Business results against the year before (team decision 2026-10-19): green better, yellow no change, red worse.
 *  The verdict comes from the backend; the chip always says it in words too. */
const BIZ_KIND: Record<string, ChangeKind> = { better: "rise", same: "none", worse: "fall" };
export const BIZ_TEXT: Record<string, string> = { better: "text-rise", same: "text-fall", worse: "text-flag" };

/** Legend for business results: three dots and three words, plus the evidence note. */
export function BizLegend({ note }: { note: string }) {
  const dot = (c: string) => <span className="inline-block h-2 w-2 rounded-full" style={{ background: c }} aria-hidden />;
  return (
    <p className="t-caption flex flex-wrap items-center gap-x-3 gap-y-1 text-muted">
      <span>vs year before:</span>
      <span className="flex items-center gap-1">{dot(KIND_BAR.rise)} better</span>
      <span className="flex items-center gap-1">{dot(KIND_BAR.none)} same</span>
      <span className="flex items-center gap-1">{dot(KIND_BAR.fall)} worse</span>
      <span>· {note}</span>
    </p>
  );
}

export function BizChip({ change, verdict }: { change: string | null | undefined; verdict: string | null | undefined }) {
  if (!change || !verdict) return <span className="t-small text-muted">—</span>;
  // One meaning per chip, as on the Q12 chips: green ▲ better, red ▼ worse, whatever way the number moved. The number's
  // own move sits beside it with its sign (+4.3 pts), so "up but worse" needs no decoding (user 2026-11-24).
  const word = verdict === "same" ? "No change" : verdict === "better" ? "Better" : "Worse";
  const arrow = verdict === "same" ? "■" : verdict === "better" ? "▲" : "▼";
  return (
    <span className="inline-flex items-center gap-2 whitespace-nowrap">
      <span className={`t-small inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-semibold ${KIND_STYLE[BIZ_KIND[verdict]]}`}>
        <span aria-hidden>{arrow}</span>
        {word}
      </span>
      {verdict !== "same" && <span className="t-small tabular-nums">{change}</span>}
    </span>
  );
}

/** Q item pill: white with a thin outline, never grey (user request 2026-11-17); red for a decline-flag item, green for a
 *  strength or a rise (team request 2026-10-19). */
/** The colour of each of this cycle's three items, as on step 1's cards: green strength, amber opportunity. */
export const ROLE_BAR = { strength: "border-l-brand", opportunity: "border-l-opp-bar" } as const;
export const ROLE_TEXT = { strength: "text-rise", opportunity: "text-opp" } as const;

export function QPill({ id, decline = false, rise = false, role, size = "md" }: { id: string; decline?: boolean; rise?: boolean; role?: "strength" | "opportunity"; size?: "sm" | "md" }) {
  return (
    <span
      className={`inline-flex shrink-0 items-center rounded-full font-bold ${size === "sm" ? "t-caption px-2 py-0.5" : "t-small px-2.5 py-0.5"} ${
        role === "strength" ? "border-2 border-brand bg-surface text-rise" : role === "opportunity" ? "border-2 border-opp-bar bg-surface text-opp" : decline ? "border border-flag-bar bg-flag-bar text-white" : rise ? "border border-brand bg-brand text-white" : "border border-ink/50 bg-surface text-ink"
      }`}
    >
      {id}
    </span>
  );
}

export function ChangeLegend({ className = "" }: { className?: string }) {
  const dot = (c: string) => <span className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: c }} aria-hidden />;
  return (
    <p className={`t-small flex flex-wrap items-center gap-x-4 gap-y-1 text-muted ${className}`}>
      <span className="flex items-center gap-1.5">{dot(KIND_BAR.rise)} Rose</span>
      <span className="flex items-center gap-1.5">{dot(KIND_BAR.none)} No change</span>
      <span className="flex items-center gap-1.5" title="Fell less than 0.15">{dot(KIND_BAR.fall)} Fell a little</span>
      <span className="flex items-center gap-1.5" title="Fell 0.15 or more">{dot(KIND_BAR.flag)} Decline flag</span>
    </p>
  );
}

/** Small line through formatted values (display only). Hidden years leave a gap. */
export function Sparkline({ values, color = "var(--muted)", width = 90, height = 26, labels = false }: { values: (string | null)[]; color?: string; width?: number; height?: number; labels?: boolean }) {
  const nums = values.map((v) => (v == null || v === "—" ? null : Number(v.replace("%", ""))));
  const shown = nums.filter((v): v is number => v != null);
  if (shown.length < 2) return <span className="t-caption text-muted">—</span>;
  const lo = Math.min(...shown), hi = Math.max(...shown);
  const pad = labels ? 14 : 3;
  const x = (i: number) => 4 + (i * (width - 8)) / Math.max(1, values.length - 1);
  const y = (v: number) => pad + ((hi - v) * (height - pad - 4)) / (hi - lo || 1);
  const pts = nums.map((v, i) => (v == null ? null : ([x(i), y(v)] as const)));
  const d = pts.filter(Boolean).map((p, i) => `${i ? "L" : "M"}${p![0]},${p![1]}`).join(" ");
  const last = pts[pts.length - 1];
  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} aria-hidden className="overflow-visible">
      <path d={d} fill="none" stroke={color} strokeWidth="1.8" />
      {labels &&
        pts.map((p, i) =>
          p ? (
            <g key={i}>
              <circle cx={p[0]} cy={p[1]} r="3.5" fill={i === pts.length - 1 ? color : "var(--surface)"} stroke={color} strokeWidth="1.6" />
              <text x={p[0]} y={p[1] - 7} textAnchor="middle" className="fill-[var(--ink)] text-[11px]">{values[i]}</text>
            </g>
          ) : null,
        )}
      {!labels && last && <circle cx={last[0]} cy={last[1]} r="2.6" fill={color} />}
    </svg>
  );
}

/* ------------------------------------------------------------------ completion ring (rule B) */

/** Segmented ring of commitment COUNTS: green done, ochre partly/in progress, grey track for the rest.
 *  Never a score or a percentage of improvement. */
export function Ring({ done, partly = 0, total, size = 64 }: { done: number; partly?: number; total: number; size?: number }) {
  const r = size / 2 - 6;
  const c = 2 * Math.PI * r;
  const seg = (n: number) => (total ? (n / total) * c : 0);
  const label = `${done} of ${total} commitments done${partly ? `, ${partly} partly` : ""}`;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={label} className="shrink-0">
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--chip)" strokeWidth="8" />
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="var(--fall-bar)"
        strokeWidth="8"
        strokeDasharray={`${seg(partly)} ${c}`}
        strokeDashoffset={-seg(done)}
        transform={`rotate(-90 ${size / 2} ${size / 2})`}
      />
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="var(--brand)"
        strokeWidth="8"
        strokeDasharray={`${seg(done)} ${c}`}
        transform={`rotate(-90 ${size / 2} ${size / 2})`}
      />
      <text x="50%" y="50%" dominantBaseline="central" textAnchor="middle" className="fill-[var(--ink)] font-semibold" style={{ fontSize: size / 4.2 }}>
        {done}/{total}
      </text>
    </svg>
  );
}

/** Selected status colors, the same everywhere (and in the evidence ring): done green, in progress amber, not started grey. */
export const STATUS_TONE: Record<string, string> = {
  not_started: "border-muted bg-chip text-ink",
  in_progress: "border-fall-bar bg-fall-bg text-fall",
  done: "border-brand bg-brand text-white",
};

/* ------------------------------------------------------------------ small pieces */

export function Note({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <p className={`t-small mt-3 text-muted ${className}`}>{children}</p>;
}

export function DraftLabel() {
  return <span className="t-caption rounded-full bg-chip px-2 py-0.5 text-muted">AI draft</span>;
}

export function Tag({ children, tone = "neutral" }: { children: React.ReactNode; tone?: "neutral" | "green" | "flag" | "fall" }) {
  const style = { neutral: "bg-chip text-muted", green: "bg-tint text-action", flag: "bg-flag-bg text-flag", fall: "bg-fall-bg text-fall" }[tone];
  return <span className={`t-caption inline-flex whitespace-nowrap rounded-full px-2 py-0.5 font-semibold ${style}`}>{children}</span>;
}

export function Empty({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="rounded-[10px] border border-dashed border-line bg-soft px-6 py-8 text-center">
      <p className="t-panel font-normal">{title}</p>
      {children && <div className="t-small mx-auto mt-2 max-w-md text-muted">{children}</div>}
    </div>
  );
}

export function CheckIcon({ className = "", size = 12 }: { className?: string; size?: number }) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 12 12" aria-hidden>
      <path d="M2.5 6.2l2.3 2.3 4.7-5" stroke="currentColor" strokeWidth="1.8" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function ArrowIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden>
      <path d="M3 9h11M10 4.5L14.5 9 10 13.5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function ChevronIcon({ className = "chev" }: { className?: string }) {
  return (
    <svg className={`${className} shrink-0 text-muted transition-transform`} width="12" height="12" viewBox="0 0 12 12" aria-hidden>
      <path d="M4 2l4 4-4 4" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export const STATUS_NAME: Record<string, string> = { not_started: "Not started", in_progress: "In progress", done: "Done" };
const STEP_ON: Record<string, string> = { not_started: "bg-chip text-ink", in_progress: "bg-fall-bg text-fall", done: "bg-brand text-white" };

/** Where it is now, on a three-stop track: the filled stop is the status; click another stop to move it there. */
export function StatusStepper({ value, onSelect, label, readOnly }: { value: string; onSelect: (status: string) => void; label: string; readOnly: boolean }) {
  return (
    <div className="inline-flex items-center rounded-full border border-line bg-surface p-0.5" role="radiogroup" aria-label={label}>
      {Object.entries(STATUS_NAME).map(([status, text], i) => {
        const on = value === status;
        return (
          <span key={status} className="flex items-center">
            {i > 0 && <span aria-hidden className="px-0.5 text-line">›</span>}
            <button
              type="button"
              role="radio"
              aria-checked={on}
              disabled={readOnly && !on}
              onClick={() => !readOnly && !on && onSelect(status)}
              className={`inline-flex min-h-9 items-center gap-1 rounded-full px-3 font-semibold ${
                on ? STEP_ON[status] : readOnly ? "text-muted/50" : "cursor-pointer text-muted hover:bg-soft hover:text-ink"
              }`}
            >
              {on && <CheckIcon />}
              {text}
            </button>
          </span>
        );
      })}
    </div>
  );
}

/** A fixed note behind a small (i), so the screen keeps its words for what to do. */
export function InfoTip({ text }: { text: string }) {
  return (
    <details className="relative">
      <summary className="t-caption flex h-6 w-6 cursor-pointer list-none items-center justify-center rounded-full border border-line font-semibold text-muted hover:bg-soft [&::-webkit-details-marker]:hidden" aria-label="About this part">
        i
      </summary>
      <p className="t-small absolute right-0 z-10 mt-1 w-72 rounded-lg border border-line bg-surface p-3 shadow-lg">{text}</p>
    </details>
  );
}
