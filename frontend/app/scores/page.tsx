"use client";

import { useState } from "react";
import { MiniBar } from "@/components/charts";
import { BandPill, BIZ_TEXT, BizChip, BizLegend, Button, Card, ChangeChip, ChangeLegend, ChevronIcon, Empty, Fold, KIND_BAR, QPill, Sparkline, Tag } from "@/components/ui";
import { api, type Scores } from "@/lib/api";
import { changeKind, LEVEL_NAME, LEVEL_ORDER, LEVEL_RANGE, splitPercentile, year } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Mode = "summary" | "years" | "percentiles";
type Year = Scores["years"][number];

/** CSV of exactly what the record holds (strings formatted by the backend). */
function downloadCsv(scores: Scores, team: string) {
  const header = ["item", ...scores.years.flatMap((y) => [`${year(y.survey_id)} mean`, `${year(y.survey_id)} change`, `${year(y.survey_id)} percentile`])];
  const rows = scores.items.map((i) => [
    `${i.item_id} ${i.label}`,
    ...scores.years.flatMap((y) =>
      y.hidden ? ["Results hidden", "", ""] : [y.items[i.item_id]?.mean ?? "", y.items[i.item_id]?.change ?? "", y.items[i.item_id]?.percentile_text ?? ""],
    ),
  ]);
  const csv = [header, ...rows].map((r) => r.map((c) => `"${c.replace(/"/g, '""')}"`).join(",")).join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([`# Synthetic demo data\n${csv}`], { type: "text/csv" }));
  a.download = `score-record-${team}.csv`;
  a.click();
}

const num = (c: string | undefined) => (c && c !== "—" ? Number(c.replace("−", "-")) : null);

/** Score record: every survey and business-result year for this team, read-only (ui_reference 5 and E). */
export default function ScoresPage() {
  const { state, teamId, minN, m } = useTeam();
  const scores = useData(api.scores);
  const results = useData(api.results);
  const [mode, setMode] = useState<Mode>("summary");
  const [open, setOpen] = useState<Record<string, boolean>>({});
  if (!scores || !results) return null;

  const years = scores.years;
  // the newest survey with enough answers; a hidden newest year never hides the earlier ones
  const shownAt = years.map((y) => !y.hidden).lastIndexOf(true);
  if (shownAt < 0) return <Empty title={scores.hidden_message} />;
  const latest = years[shownAt];
  const prev = years[shownAt - 1];
  const newestHidden = shownAt < years.length - 1 ? years[years.length - 1] : null;

  const cards = (state?.cycle.step ?? 0) >= 1 ? results.cards ?? [] : [];
  const picked = new Set(cards.map((c) => c.item_id));
  const text = Object.fromEntries((results.items ?? []).map((i) => [i.item_id, i.text]));
  const items = scores.items;
  const cur = (id: string) => latest.items[id];
  const q12 = items.filter((i) => i.level);
  const flagged = q12.filter((i) => cur(i.item_id)?.decline);
  const rise = [...q12].sort((a, b) => (num(cur(b.item_id)?.change) ?? -9) - (num(cur(a.item_id)?.change) ?? -9))[0];
  const levelInfo = (l: string) => results.levels?.find((x) => x.level === l);
  const levelItems = (l: string) => items.filter((i) => i.level === l);
  const counts = (l: string) => {
    const k = levelItems(l).map((i) => changeKind(cur(i.item_id)?.change, cur(i.item_id)?.decline));
    const n = (kind: string) => k.filter((x) => x === kind).length;
    return { flag: n("flag"), fall: n("fall"), rise: n("rise") };
  };
  const worst = (l: string) => {
    const c = counts(l);
    return c.flag ? "flag" : c.fall ? "fall" : "rise";
  };
  const fromTo = (id: string) => (
    <p className="t-small text-muted">
      {prev && !prev.hidden ? `${year(prev.survey_id)} ${prev.items[id]?.mean ?? "—"} → ` : ""}
      {year(latest.survey_id)} {cur(id)?.mean}
    </p>
  );
  const isOpen = (l: string) => open[l] ?? counts(l).flag > 0;
  const jump = (l: string) => {
    setOpen((s) => ({ ...s, [l]: true }));
    requestAnimationFrame(() => document.getElementById(`level-${l}`)?.scrollIntoView({ behavior: "smooth", block: "start" }));
  };

  const row = (id: string) => {
    const v = cur(id);
    const decline = Boolean(v?.decline);
    const kind = changeKind(v?.change, decline);
    return (
      <tr key={id} className={`border-t border-line align-middle ${decline ? "bg-flag-row shadow-[inset_4px_0_0_var(--flag-bar)]" : ""}`}>
        <th scope="row" className="py-3 pl-4 pr-3 text-left font-bold">{id}</th>
        <td className="py-3 pr-4">
          <span className="voice text-[1.0625rem]">{text[id]}</span>
          {(decline || picked.has(id)) && (
            <span className="mt-1 flex flex-wrap gap-1.5">
              {decline && <Tag tone="flag">Decline</Tag>}
              {picked.has(id) && <Tag tone={decline ? "flag" : "neutral"}>This cycle’s item</Tag>}
            </span>
          )}
        </td>
        {mode === "summary" && (
          <>
            <td className="py-3 pr-3 text-right text-[1.125rem] font-bold">{v?.mean ?? "—"}</td>
            <td className="py-3 pr-3">
              <span className="flex items-center justify-end gap-2">
                <MiniBar change={v?.change ?? "—"} decline={decline} />
                <ChangeChip change={v?.change} decline={decline} />
              </span>
            </td>
            <td className="py-3 pr-3">
              <Sparkline values={years.map((y: Year) => (y.hidden ? null : y.items[id]?.mean ?? null))} color={KIND_BAR[kind]} />
            </td>
            <td className="py-3 pr-4 text-right"><BandPill text={splitPercentile(v?.percentile_text)[0]} band={splitPercentile(v?.percentile_text)[1]} /></td>
          </>
        )}
        {mode === "years" &&
          years.map((y, i) => (
            <td key={y.survey_id} className={`py-3 pr-4 text-right ${i === years.length - 1 ? "text-[1.125rem] font-bold" : "text-muted"}`}>
              {y.hidden ? "Results hidden" : y.items[id]?.mean ?? "—"}
            </td>
          ))}
        {mode === "percentiles" &&
          years.map((y, i) => (
            <td key={y.survey_id} className={`py-3 pr-4 text-right ${i === years.length - 1 ? "font-bold" : "text-muted"}`}>
              {y.hidden ? "Results hidden" : y.items[id]?.percentile_text ?? "—"}
            </td>
          ))}
      </tr>
    );
  };

  const cols =
    mode === "summary"
      ? [year(latest.survey_id), `Change since ${prev ? year(prev.survey_id) : "—"}`, `${year(years[0].survey_id)} to ${year(latest.survey_id)}`, "Percentile"]
      : years.map((y) => year(y.survey_id));
  const colCount = 2 + cols.length;

  return (
    <div className="mx-auto w-full max-w-[1040px] space-y-6 pb-12">
      <header className="flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1">
          <h1 className="t-title">Score record</h1>
          <p className="mt-2 text-[1.0625rem] text-muted">
            Every Q12 number this team has, {year(years[0].survey_id)} to {year(latest.survey_id)}. Start with the three cards, then open a level.
          </p>
          {newestHidden && (
            <p role="status" className="t-small mt-3 rounded-lg bg-fall-bg px-3 py-2 text-ink">
              {year(newestHidden.survey_id)} survey: {scores.hidden_message} Showing {year(latest.survey_id)}, the newest year with enough answers.
            </p>
          )}
        </div>
        <Button onClick={() => downloadCsv(scores, teamId)}>
          <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden>
            <path d="M8 2.5v8M4.5 7L8 10.5 11.5 7M3 13.5h10" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          Download CSV
        </Button>
      </header>

      {/* What to notice: number first, the change, then one short "last survey → now" line */}
      <div className="grid gap-4 md:grid-cols-3">
        {flagged.length ? (
          <Card className="!border-2 !border-flag-bar p-5">
            <p className="t-small flex items-center gap-1.5 font-semibold text-flag">
              <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden>
                <path d="M8 2L14.5 13.5h-13z" stroke="currentColor" strokeWidth="1.5" fill="none" strokeLinejoin="round" />
                <path d="M8 6.5v3.2M8 11.4v.1" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
              </svg>
              Needs attention
              {flagged.length > 1 && <span className="ml-auto font-normal text-muted">+{flagged.length - 1} more</span>}
            </p>
            <p className="mt-2 flex items-center gap-2">
              <QPill id={flagged[0].item_id} decline />
              <span className="t-figure">{cur(flagged[0].item_id).mean}</span>
              <ChangeChip change={cur(flagged[0].item_id).change} decline large />
            </p>
            <p className="mt-2 font-semibold">{flagged[0].label}</p>
            {fromTo(flagged[0].item_id)}
            {picked.has(flagged[0].item_id) && (
              <p className="mt-2">
                <Tag tone="flag">This cycle’s item</Tag>
              </p>
            )}
          </Card>
        ) : (
          <Card className="p-5">
            <p className="t-small font-semibold">Needs attention</p>
            <p className="mt-2 text-[1.25rem] font-semibold">No decline flags</p>
          </Card>
        )}
        <Card className="p-5">
          <p className="t-small font-semibold">Overall engagement</p>
          <p className="mt-2 flex items-center gap-2">
            <span className="t-figure">{latest.overall}</span>
            <ChangeChip change={latest.overall_change} large />
          </p>
          <p className="mt-2 flex items-center gap-2">
            <BandPill text={splitPercentile(latest.overall_percentile_text)[0]} band={splitPercentile(latest.overall_percentile_text)[1]} />
            <span className="t-caption text-muted">Synthetic Benchmark</span>
          </p>
          <p className="t-small text-muted">
            {prev ? `${year(prev.survey_id)} ${prev.overall ?? "—"} → ` : ""}
            {year(latest.survey_id)} {latest.overall}
          </p>
        </Card>
        {rise && (
          <Card className="!border-2 !border-brand p-5">
            <p className="t-small font-semibold text-action">Biggest change up</p>
            <p className="mt-2 flex items-center gap-2">
              <QPill id={rise.item_id} rise />
              <span className="t-figure">{cur(rise.item_id)?.mean}</span>
              <ChangeChip change={cur(rise.item_id)?.change} large />
            </p>
            <p className="mt-2 font-semibold">{rise.label}</p>
            {fromTo(rise.item_id)}
          </Card>
        )}
      </div>

      {/* Items by need level */}
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 px-5 pb-3 pt-5">
          <h2 className="t-section mr-auto">
            Items by need level, {year(latest.survey_id)} compared with {prev ? year(prev.survey_id) : "—"}
          </h2>
          <div className="flex rounded-lg bg-soft p-1" role="group" aria-label="Columns">
            {(
              [
                ["summary", "Summary"],
                ["years", "Every year"],
                ["percentiles", "Percentiles"],
              ] as const
            ).map(([k, label]) => (
              <button
                key={k}
                type="button"
                aria-pressed={mode === k}
                onClick={() => setMode(k)}
                className={`press cursor-pointer rounded-md px-3.5 py-1.5 ${mode === k ? "bg-surface font-semibold shadow-sm" : ""}`}
              >
                {label}
              </button>
            ))}
          </div>
          <Button onClick={() => setOpen(Object.fromEntries(LEVEL_ORDER.map((l) => [l, true])))}>Open all</Button>
          <Button onClick={() => setOpen(Object.fromEntries(LEVEL_ORDER.map((l) => [l, false])))}>Close all</Button>
        </div>
        <div className="flex flex-wrap items-center gap-2 px-5 pb-4">
          <span className="t-small text-muted">Jump to a level</span>
          {LEVEL_ORDER.map((l) => (
            <button key={l} type="button" onClick={() => jump(l)} className="press t-small inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-line px-3 py-1 hover:bg-soft">
              <span className="h-2 w-2 rounded-full" style={{ background: KIND_BAR[worst(l) as "flag"] }} aria-hidden />
              <span className="font-semibold">{LEVEL_NAME[l]}</span>
              <span className="text-muted">{LEVEL_RANGE[l]}</span>
            </button>
          ))}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="t-small text-muted">
              <tr className="border-t border-line">
                <th className="py-2 pl-4 text-left font-semibold" colSpan={2}>
                  Item
                </th>
                {cols.map((c, i) => (
                  <th key={c} className={`py-2 pr-4 font-semibold ${mode === "summary" && i === 2 ? "text-left" : "text-right"}`}>
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            {LEVEL_ORDER.map((l) => {
              const c = counts(l);
              const info = levelInfo(l);
              const flagLevel = c.flag > 0;
              const parts = [
                c.flag && <span key="f" className="font-semibold text-flag">{c.flag} decline flag{c.flag > 1 ? "s" : ""}</span>,
                c.fall && <span key="s" className="font-semibold text-fall">{c.fall} small fall{c.fall > 1 ? "s" : ""}</span>,
                c.rise && <span key="r" className="font-semibold text-rise">{c.rise} rose</span>,
              ].filter(Boolean);
              return (
                <tbody key={l} id={`level-${l}`} className="scroll-mt-4">
                  <tr className={`cursor-pointer border-t border-line ${flagLevel ? "shadow-[inset_4px_0_0_var(--flag-bar)]" : "shadow-[inset_4px_0_0_var(--line)]"}`} onClick={() => setOpen((s) => ({ ...s, [l]: !isOpen(l) }))}>
                    <td colSpan={colCount} className="px-4 py-3.5">
                      <div className="flex flex-wrap items-center gap-3">
                        <button type="button" aria-expanded={isOpen(l)} aria-controls={`level-${l}`} className="cursor-pointer">
                          <ChevronIcon className={isOpen(l) ? "rotate-90" : ""} />
                          <span className="sr-only">{isOpen(l) ? "Close" : "Open"} {LEVEL_NAME[l]}</span>
                        </button>
                        <div>
                          <p className="text-[1.125rem] font-semibold">{LEVEL_NAME[l]}</p>
                          <p className="t-small text-muted">
                            {LEVEL_RANGE[l].replace("–", " to Q")} · {levelItems(l).length} items
                            {parts.map((p, i) => (
                              <span key={i}> · {p}</span>
                            ))}
                          </p>
                        </div>
                        <span className="ml-auto flex items-center gap-2">
                          <span className="t-small text-muted">Level mean</span>
                          <span className="text-[1.25rem] font-semibold">{latest.levels[l]}</span>
                          {info && <ChangeChip change={info.change} />}
                        </span>
                      </div>
                    </td>
                  </tr>
                  {isOpen(l) && levelItems(l).map((i) => row(i.item_id))}
                </tbody>
              );
            })}
            <tbody>
              <tr className="border-t border-line">
                <td colSpan={colCount} className="t-small px-4 pb-1 pt-4 font-semibold uppercase tracking-wide text-muted">
                  Overall satisfaction · <span className="normal-case">not part of the Q12 levels</span>
                </td>
              </tr>
              {items.filter((i) => !i.level).map((i) => row(i.item_id))}
            </tbody>
          </table>
        </div>
        <div className="border-t border-line px-5 py-3">
          <ChangeLegend />
        </div>
      </Card>

      {/* Business results */}
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-baseline gap-3 px-5 pb-3 pt-5">
          <h2 className="t-section mr-auto">Business results</h2>
          <BizLegend note={scores.evidence_note} />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="t-small text-muted">
              <tr className="border-t border-line">
                <th className="py-2 pl-5 text-left font-semibold">Measure</th>
                {scores.kpis[0]?.values.map((v) => (
                  <th key={v.period_id} className="py-2 pr-5 text-right font-semibold">
                    {year(v.period_id)}
                  </th>
                ))}
                <th className="py-2 pr-5 text-right font-semibold">Since the year before</th>
              </tr>
            </thead>
            <tbody>
              {scores.kpis.map((k) => {
                const last = k.values[k.values.length - 1];
                return (
                  <tr key={k.metric_id} className="border-t border-line">
                    <th scope="row" className="py-3 pl-5 text-left font-normal">
                      <span className="font-semibold">{k.label}</span>{" "}
                      {state?.goal?.metric_id === k.metric_id && <Tag tone="green">This cycle’s goal</Tag>}
                      <span className="t-small block text-muted">better when {k.better}</span>
                    </th>
                    {k.values.map((v, i) => (
                      <td
                        key={v.period_id}
                        className={`py-3 pr-5 text-right ${i === k.values.length - 1 ? `text-[1.125rem] font-bold ${BIZ_TEXT[v.verdict ?? ""] ?? ""}` : "text-muted"}`}
                      >
                        {v.value}
                      </td>
                    ))}
                    <td className="py-3 pr-5 text-right">
                      <BizChip change={last.change} verdict={last.verdict} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>

      <Fold title="How these numbers are made">
        <ul className="t-small list-disc space-y-1.5 pl-5 text-muted">
          <li>Means are team-level averages of the 1–5 answers, rounded half up to two decimals.</li>
          <li>A decline flag means the item fell 0.15 or more since the previous survey.</li>
          <li>{results.synthetic_benchmark_note}</li>
          {minN != null && <li>Results show for teams of {minN} or more. Smaller teams see: “{m("RESULTS_HIDDEN")}”</li>}
          <li>Business results are for reference only; they are not evidence of cause.</li>
        </ul>
      </Fold>
    </div>
  );
}
