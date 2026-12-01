"use client";

import { useEffect, useState } from "react";
import { InfoTip } from "@/components/ui";
import { api, type AiMonitor, type AiReliance } from "@/lib/api";

const EVERY = 30_000;
const STATUS = {
  ok: { icon: "✓", word: "Working", look: "bg-rise-bg text-rise" },
  look: { icon: "!", word: "Needs a look", look: "bg-fall-bg text-fall" },
  down: { icon: "✕", word: "Not answering", look: "bg-flag-bg text-flag" },
  quiet: { icon: "–", word: "No calls today", look: "bg-soft text-ink" },
};
const PERIOD: [number, string][] = [[1, "24 hours"], [7, "7 days"], [30, "30 days"]];

/** Live AI monitoring and what becomes of its suggestions (user 2026-11-30, OPEN_ITEMS #110): read again every 30 seconds,
 *  no model call, counts only. Every number and alert comes from the back end. */
export function AiPanels() {
  const [days, setDays] = useState(1);
  const [data, setData] = useState<{ health: AiMonitor; reliance: AiReliance } | null>(null);
  const [lost, setLost] = useState(false);

  useEffect(() => {
    let on = true;
    const read = () =>
      api.monitor(days).then(
        (d) => on && (setData(d), setLost(false)),
        () => on && setLost(true), // an old answer must not look live
      );
    read();
    const t = setInterval(() => !document.hidden && read(), EVERY);
    document.addEventListener("visibilitychange", read);
    return () => {
      on = false;
      clearInterval(t);
      document.removeEventListener("visibilitychange", read);
    };
  }, [days]);

  if (!data) return lost ? <p className="font-semibold text-flag">The app can’t be reached.</p> : null;
  return (
    <>
      <Health h={data.health} days={days} setDays={setDays} lost={lost} />
      <Reliance r={data.reliance} />
    </>
  );
}

function time(iso: string): string {
  return new Date(iso).toLocaleString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit", second: "2-digit" });
}

function Health({ h, days, setDays, lost }: { h: AiMonitor; days: number; setDays: (d: number) => void; lost: boolean }) {
  const s = STATUS[h.status];
  return (
    <section className="rounded-lg border border-line bg-surface p-5" aria-label="The AI now">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="t-section">The AI now</h2>
        <span className={`rounded-full px-3 py-1 font-semibold ${s.look}`} role="status">
          <span aria-hidden className="mr-1.5">{s.icon}</span>
          {s.word}
        </span>
        <span className={lost ? "font-semibold text-flag" : "flex items-center gap-1.5"}>
          {lost ? "Connection lost" : (
            <>
              <span aria-hidden className="h-2 w-2 animate-pulse rounded-full bg-brand motion-reduce:animate-none" />
              Live · {time(h.checked_at)}
            </>
          )}
        </span>
        <span className="ml-auto flex items-center gap-2">
          <span className="flex rounded-full border border-line p-0.5" role="group" aria-label="Period">
            {PERIOD.map(([d, label]) => (
              <button key={d} type="button" aria-pressed={days === d} onClick={() => setDays(d)}
                className={`min-h-9 cursor-pointer rounded-full px-3 font-semibold ${days === d ? "bg-tint text-action" : "hover:bg-soft"}`}>
                {label}
              </button>
            ))}
          </span>
          <InfoTip text="Read again every 30 seconds while this page is open. Status and alerts look at the last 24 hours. Stopped: our checks held the text back. Failed: no usable answer came. The app sends no alert outside this page." />
        </span>
      </div>
      {h.alerts.length > 0 && (
        <ul className="mt-4 space-y-2">
          {h.alerts.map((a) => (
            <li key={a.key} className={`flex items-center gap-2.5 rounded-lg px-4 py-2.5 font-semibold ${a.level === "high" ? "bg-flag-bg text-flag" : "bg-fall-bg text-fall"}`}>
              <span aria-hidden>{a.level === "high" ? "✕" : "!"}</span>
              {a.text}
            </li>
          ))}
        </ul>
      )}
      <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-4">
        <Tile big={h.answered_rate ?? "–"} label={`Answered · ${h.calls} ${h.calls === 1 ? "call" : "calls"}`} good />
        <Tile big={String(h.caught)} label="Stopped by our checks" warn={h.caught > 0} />
        <Tile big={String(h.failed)} label="Failed" bad={h.failed > 0} />
        <Tile big={h.slowest ?? "–"} label="Wait, 95 in 100 within" />
      </div>
      {h.calls > 0 && (
        <ul className="mt-4 divide-y divide-line">
          {h.agents.filter((a) => a.calls > 0).map((a) => (
            <li key={a.name} className="grid grid-cols-[10rem_1fr_auto] items-center gap-3 py-2 max-sm:grid-cols-[1fr_auto]">
              <span className="font-semibold">{a.name}</span>
              <Bar parts={[[a.answered, "bg-brand"], [a.caught, "bg-fall-bar"], [a.failed, "bg-flag-bar"]]}
                label={`${a.answered} answered, ${a.caught} stopped, ${a.failed} failed`} className="max-sm:order-last max-sm:col-span-2" />
              <span className="text-right">{a.calls} {a.calls === 1 ? "call" : "calls"}</span>
            </li>
          ))}
        </ul>
      )}
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2">
        {h.calls > 0 && <Legend items={[["bg-brand", "Answered"], ["bg-fall-bar", "Stopped"], ["bg-flag-bar", "Failed"]]} />}
        <span className="ml-auto flex flex-wrap gap-2 max-sm:ml-0">
          <Rating n={h.ratings.good} word="Good" look="bg-rise-bg text-rise" />
          <Rating n={h.ratings.fine} word="Fine" look="bg-soft" />
          <Rating n={h.ratings.bad} word="Bad" look={h.ratings.bad ? "bg-flag-bg text-flag" : "bg-soft"} />
        </span>
      </div>
    </section>
  );
}

function Reliance({ r }: { r: AiReliance }) {
  const none = !r.kept.denominator;
  return (
    <section className="rounded-lg border border-line bg-surface p-5" aria-label="Do people check the AI?">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="t-section">Do people check the AI?</h2>
        <span className={`ml-auto rounded-full px-3 py-1 font-semibold ${r.user_tests ? "bg-rise-bg text-rise" : "bg-fall-bg text-fall"}`}>
          {r.user_tests ? `✓ ${r.user_tests} user tests` : "No user test yet"}
        </span>
        <InfoTip text="Each AI suggestion compared with what was confirmed. Kept means word for word, which may be because it was right, so there is no target. Reading aloud and trust are seen only in user tests with people." />
      </div>
      {none ? (
        <p className="mt-3 text-muted">Nothing to count yet</p>
      ) : (
        <>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <Tile big={r.kept.rate ?? "–"} label={`Kept word for word · ${r.kept.numerator} of ${r.kept.denominator}`} />
            <Tile big={r.untouched.rate ?? "–"} label={`Confirmed with no change · ${r.untouched.numerator} of ${r.untouched.denominator}`} />
          </div>
          <ul className="mt-4 divide-y divide-line">
            {r.parts.filter((p) => p.total > 0).map((p) => (
              <li key={p.name} className="grid grid-cols-[10rem_1fr_auto] items-center gap-3 py-2 max-sm:grid-cols-[1fr_auto]">
                <span className="font-semibold">{p.name}</span>
                <Bar parts={[[p.kept, "bg-ink"], [p.edited, "bg-brand"], [p.removed, "bg-fall-bar"]]}
                  label={`${p.kept} kept, ${p.edited} edited, ${p.removed} removed`} className="max-sm:order-last max-sm:col-span-2" />
                <span className="text-right">{p.kept} of {p.total} kept</span>
              </li>
            ))}
          </ul>
          <div className="mt-3"><Legend items={[["bg-ink", "Kept"], ["bg-brand", "Edited"], ["bg-fall-bar", "Removed"]]} /></div>
        </>
      )}
    </section>
  );
}

function Tile({ big, label, good, warn, bad }: { big: string; label: string; good?: boolean; warn?: boolean; bad?: boolean }) {
  return (
    <div className="rounded-lg bg-soft px-4 py-3">
      <p className={`text-[1.75rem] font-bold leading-tight ${bad ? "text-flag" : warn ? "text-fall" : good && big !== "–" ? "text-rise" : ""}`}>{big}</p>
      <p className="font-semibold">{label}</p>
    </div>
  );
}

function Bar({ parts, label, className = "" }: { parts: [number, string][]; label: string; className?: string }) {
  return (
    <span role="img" aria-label={label} title={label} className={`flex h-3 gap-0.5 overflow-hidden rounded-full ${className}`}>
      {parts.map(([n, look], i) => n > 0 && <span key={i} className={look} style={{ flexGrow: n, flexBasis: 0 }} />)}
    </span>
  );
}

function Legend({ items }: { items: [string, string][] }) {
  return (
    <span className="flex flex-wrap gap-4">
      {items.map(([look, word]) => (
        <span key={word} className="flex items-center gap-1.5">
          <span aria-hidden className={`h-3 w-3 rounded-sm ${look}`} />
          {word}
        </span>
      ))}
    </span>
  );
}

function Rating({ n, word, look }: { n: number; word: string; look: string }) {
  return <span className={`rounded-full px-3 py-1 font-semibold ${look}`}>{n} {word}</span>;
}
