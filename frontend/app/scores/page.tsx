"use client";

import { useState } from "react";
import { BIZ_TEXT, BizChip, BizLegend, Button, Card, ChangeChip, ChangeLegend, ChevronIcon, Empty, Fold, KIND_BAR, QPill, Sparkline, Tag } from "@/components/ui";
import { api, type Scores } from "@/lib/api";
import { changeKind, LEVEL_NAME, LEVEL_ORDER, LEVEL_RANGE, year } from "@/lib/format";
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
  const fromTo = (id: string) => (
    <p className="t-small">
      {prev && !prev.hidden ? `${year(prev.survey_id)} ${prev.items[id]?.mean ?? "—"} → ` : ""}
      {year(latest.survey_id)} {cur(id)?.mean}
    </p>
  );
  const isOpen = (l: string) => open[l] ?? counts(l).flag > 0;

  const row = (id: string) => {
    const v = cur(id);
    const isLevelItem = Boolean(items.find((i) => i.item_id === id)?.level);
    const decline = Boolean(v?.decline);
    const kind = changeKind(v?.change, decline);
    return (
      // an item under an open level: indented, on a light ground, plain type, so it reads as part of that level
      <tr key={id} className={`border-t border-line/60 align-middle ${isLevelItem ? "bg-soft/60" : ""} ${decline ? "bg-flag-row shadow-[inset_4px_0_0_var(--flag-bar)]" : ""}`}>
        <th scope="row" className={`py-2.5 pr-3 text-left font-semibold ${isLevelItem ? "pl-12" : "pl-4"}`}>{id}</th>
        <td className="py-2.5 pr-4">
          {/* Q00 is not a Q12 item: its short name, the full question on hover (user 2026-11-24: too many words) */}
          {isLevelItem ? (
            <span>
              {text[id]}
              {picked.has(id) && !decline && <span className="t-small ml-2 rounded-full bg-tint px-2 py-0.5 font-semibold text-action">This cycle’s item</span>}
            </span>
          ) : (
            <span className="font-semibold" title={text[id]}>
              Overall satisfaction <span className="t-small font-normal text-muted">· not a Q12 item</span>
            </span>
          )}
          {(decline || (picked.has(id) && !isLevelItem)) && (
            <span className="mt-1 flex flex-wrap gap-1.5">
              {decline && <Tag tone="flag">Decline</Tag>}
              {picked.has(id) && <Tag tone={decline ? "flag" : "neutral"}>This cycle’s item</Tag>}
            </span>
          )}
        </td>
        {mode === "summary" && (
          <>
            <td className="py-2.5 pr-3 text-right font-semibold">{v?.mean ?? "—"}</td>
            <td className="py-2.5 pr-3">
              <span className="flex items-center justify-end">
                <ChangeChip change={v?.change} decline={decline} />
              </span>
            </td>
            <td className="py-2.5 pr-3">
              <Sparkline values={years.map((y: Year) => (y.hidden ? null : y.items[id]?.mean ?? null))} color={KIND_BAR[kind]} />
            </td>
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
      ? [year(latest.survey_id), `Change since ${prev ? year(prev.survey_id) : "—"}`, `${year(years[0].survey_id)} to ${year(latest.survey_id)}`]
      : years.map((y) => year(y.survey_id));

  return (
    <div className="mx-auto w-full max-w-[1040px] space-y-6 pb-12">
      <header className="flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1">
          <h1 className="t-title">Score record</h1>
          {/* how to read this page, as a path to follow rather than a sentence (user 2026-11-24) */}
          <ol className="mt-3 flex flex-wrap items-center gap-2" aria-label="How to read this page">
            {[
              ["What changed", "the three cards"],
              ["Each item", "open a level below"],
              ["Go further", "Ask, or download"],
            ].map(([head, sub], i) => (
              <li key={head} className="flex items-center gap-2">
                {i > 0 && <span aria-hidden className="text-muted">→</span>}
                <span className="inline-flex items-baseline gap-1.5 rounded-full bg-tint px-3 py-1">
                  <span className="font-semibold text-action">{head}</span>
                  <span className="t-small">{sub}</span>
                </span>
              </li>
            ))}
            <li className="t-small ml-1 text-muted">
              {year(years[0].survey_id)}–{year(latest.survey_id)}
            </li>
          </ol>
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
            <p className="mt-2 flex items-center gap-2">
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand text-white" aria-hidden>
                ✓
              </span>
              <span className="t-section">Nothing flagged</span>
            </p>
            <p className="mt-1">No item fell enough to flag.</p>
          </Card>
        )}
        <Card className="p-5">
          <p className="t-small font-semibold">Overall engagement</p>
          <p className="mt-2 flex items-center gap-2">
            <span className="t-figure">{latest.overall}</span>
            <ChangeChip change={latest.overall_change} large />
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
            Each item, by level · {year(latest.survey_id)} vs {prev ? year(prev.survey_id) : "—"}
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
                title={k === "percentiles" ? "Against a synthetic benchmark (demo data)" : undefined}
                onClick={() => setMode(k)}
                className={`press cursor-pointer rounded-md px-3.5 py-1.5 ${mode === k ? "bg-surface font-semibold shadow-sm" : ""}`}
              >
                {label}
              </button>
            ))}
          </div>
          {(() => {
            const allOpen = LEVEL_ORDER.every((l) => isOpen(l));
            return <Button onClick={() => setOpen(Object.fromEntries(LEVEL_ORDER.map((l) => [l, !allOpen])))}>{allOpen ? "Close all" : "Open all"}</Button>;
          })()}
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
              // one colour per level, so the eye lands where something fell (user 2026-11-24)
              const tone = c.flag ? "flag" : c.fall ? "fall" : "rise";
              const BAR = { flag: KIND_BAR.flag, fall: KIND_BAR.fall, rise: KIND_BAR.rise } as const;
              const parts = [
                c.flag && <span key="f" className="t-small rounded-full bg-flag-bg px-2.5 py-0.5 font-semibold text-flag">▼ {c.flag} decline flag{c.flag > 1 ? "s" : ""}</span>,
                c.fall && <span key="s" className="t-small rounded-full bg-flag-bg px-2.5 py-0.5 font-semibold text-flag">▼ {c.fall} fell a little</span>,
                c.rise && <span key="r" className="t-small rounded-full bg-rise-bg px-2.5 py-0.5 font-semibold text-rise">▲ {c.rise} rose</span>,
              ].filter(Boolean);
              return (
                <tbody key={l} id={`level-${l}`} className="scroll-mt-4">
                  <tr
                    className={`cursor-pointer border-t border-line hover:bg-soft ${tone === "rise" ? "" : tone === "fall" ? "bg-flag-bg/25" : "bg-flag-bg/50"}`}
                    style={{ boxShadow: `inset 5px 0 0 ${BAR[tone]}` }}
                    onClick={() => setOpen((s) => ({ ...s, [l]: !isOpen(l) }))}
                  >
                    {/* the name spans the item columns; every number sits under its own column header, as on item rows */}
                    <td colSpan={2} className="py-3.5 pl-4 pr-3">
                      <div className="flex items-center gap-3">
                        <button type="button" aria-expanded={isOpen(l)} aria-controls={`level-${l}`} className="cursor-pointer">
                          <ChevronIcon className={isOpen(l) ? "rotate-90" : ""} />
                          <span className="sr-only">{isOpen(l) ? "Close" : "Open"} {LEVEL_NAME[l]}</span>
                        </button>
                        <div>
                          <p className="flex flex-wrap items-center gap-2">
                            <span className="t-section">{LEVEL_NAME[l]}</span>
                            {tone !== "rise" && <span className="t-small rounded-full bg-ink px-2 py-0.5 font-semibold text-white">Look here</span>}
                          </p>
                          <p className="mt-1 flex flex-wrap items-center gap-1.5">
                            {parts}
                            <span className="t-small text-muted">{LEVEL_RANGE[l]}</span>
                          </p>
                        </div>
                      </div>
                    </td>
                    {mode === "summary" && (
                      <>
                        <td className="t-section py-3.5 pr-3 text-right">{latest.levels[l]}</td>
                        <td className="py-3.5 pr-3">
                          <span className="flex justify-end">{info && <ChangeChip change={info.change} large />}</span>
                        </td>
                        <td className="py-3.5 pr-3">
                          <Sparkline values={years.map((y: Year) => (y.hidden ? null : y.levels?.[l] ?? null))} color={KIND_BAR[tone]} />
                        </td>
                      </>
                    )}
                    {mode === "years" &&
                      years.map((y, i) => (
                        <td key={y.survey_id} className={`py-3.5 pr-4 text-right ${i === years.length - 1 ? "t-section" : ""}`}>
                          {y.hidden ? "—" : y.levels?.[l] ?? "—"}
                        </td>
                      ))}
                    {mode === "percentiles" && years.map((y) => <td key={y.survey_id} />)}
                  </tr>
                  {isOpen(l) && levelItems(l).map((i) => row(i.item_id))}
                </tbody>
              );
            })}
            <tbody>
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
        {/* the headline first: how many measures moved which way in the newest year, and the goal's own move */}
        {(() => {
          const lastOf = (k: (typeof scores.kpis)[number]) => k.values[k.values.length - 1];
          const n = (v: string) => scores.kpis.filter((k) => lastOf(k)?.verdict === v).length;
          const goal = scores.kpis.find((k) => k.metric_id === state?.goal?.metric_id);
          const latestYear = scores.kpis[0] ? year(lastOf(scores.kpis[0]).period_id) : "";
          if (!scores.kpis.length) return null;
          return (
            <div className="flex flex-wrap items-center gap-2 px-5 pb-4">
              <span className="font-semibold">In {latestYear}:</span>
              {n("worse") > 0 && <span className="rounded-full bg-flag-bg px-3 py-1 font-semibold text-flag">▼ {n("worse")} worse</span>}
              {n("better") > 0 && <span className="rounded-full bg-rise-bg px-3 py-1 font-semibold text-rise">▲ {n("better")} better</span>}
              {n("same") > 0 && <span className="rounded-full bg-fall-bg px-3 py-1 font-semibold text-fall">■ {n("same")} no change</span>}
              {goal && lastOf(goal)?.verdict && (
                <span className="ml-auto rounded-full border border-line px-3 py-1">
                  Your goal, {goal.label.toLowerCase()}:{" "}
                  <span className={`font-semibold ${BIZ_TEXT[lastOf(goal).verdict ?? ""] ?? ""}`}>{lastOf(goal).verdict === "same" ? "no change" : lastOf(goal).verdict}</span>
                </span>
              )}
            </div>
          );
        })()}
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
                  <tr
                    key={k.metric_id}
                    className={`border-t border-line ${state?.goal?.metric_id === k.metric_id ? "bg-tint/40" : ""}`}
                    style={{ boxShadow: `inset 5px 0 0 ${last.verdict === "better" ? "var(--rise-bar)" : last.verdict === "worse" ? "var(--flag-bar)" : last.verdict === "same" ? "var(--fall-bar)" : "transparent"}` }}
                  >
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
