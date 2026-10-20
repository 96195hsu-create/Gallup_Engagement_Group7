"use client";

import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { DivergingBars, DotPair, TrendChart } from "@/components/charts";
import { MultiTrend } from "@/components/MultiTrend";
import { BIZ_TEXT, BizChip, BizLegend, Card, ChangeChip, ChangeLegend, Empty, KIND_BAR, Note, Sparkline, Tag } from "@/components/ui";
import { api, type Scores } from "@/lib/api";
import { changeKind, LEVEL_NAME, LEVEL_ORDER, LEVEL_RANGE, splitPercentile, unsigned, year } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

// Favorite view: item codes only, never data (ui_reference G). Demo 0 has one demo user, so it is kept in
// this browser; the SPEC addition (user_preferences table) is still to confirm.
const FAV_KEY = "sota.overview.favourite"; // storage key kept as is, so views saved before still open
type Fav = { items: string[]; saved_at: string };

const FAV_EVENT = "sota-favorite-change";

// Read straight from storage on every render (no effect), so a saved favorite always opens after a reload.
function readFavRaw(): string | null {
  try {
    return localStorage.getItem(FAV_KEY);
  } catch {
    return null;
  }
}
function subscribeFav(cb: () => void) {
  window.addEventListener("storage", cb);
  window.addEventListener(FAV_EVENT, cb);
  return () => {
    window.removeEventListener("storage", cb);
    window.removeEventListener(FAV_EVENT, cb);
  };
}
function parseFav(raw: string | null): Fav | null {
  try {
    return raw ? (JSON.parse(raw) as Fav) : null;
  } catch {
    return null;
  }
}

const Q12 = Array.from({ length: 12 }, (_, i) => `Q${String(i + 1).padStart(2, "0")}`);

function Tile({ label, children, flag = false }: { label: string; children: React.ReactNode; flag?: boolean }) {
  return (
    <Card className={`p-5 ${flag ? "!border-2 !border-flag-bar" : ""}`}>
      <p className={`t-small ${flag ? "font-semibold text-flag" : "text-muted"}`}>{label}</p>
      <div className="mt-1">{children}</div>
    </Card>
  );
}

/** Headline built from a fixed template (no model call). */
function headline(years: Scores["years"], i: number, flagged: { id: string; label: string }[]) {
  const ch = years[i]?.overall_change;
  let streak = 0;
  for (let j = i; j > 0 && years[j].overall_change?.startsWith("+"); j--) streak++;
  const ord = ["", "", "second", "third", "fourth"][streak];
  const first =
    !ch || ch === "—"
      ? "This is the first survey for this team."
      : ch.startsWith("+")
        ? streak >= 2
          ? `Engagement rose for the ${ord} survey in a row.`
          : `Engagement rose since ${year(years[i - 1].survey_id)}.`
        : ch === "0.00"
          ? "Engagement held steady."
          : `Engagement fell since ${year(years[i - 1].survey_id)}.`;
  const second = flagged.length === 0 ? null : flagged.length === 1 ? (
    <>
      One item fell:{" "}
      <span className="text-flag">
        {flagged[0].id}, {flagged[0].label.charAt(0).toLowerCase() + flagged[0].label.slice(1)}.
      </span>
    </>
  ) : (
    <>
      {flagged.length} items fell 0.15 or more: <span className="text-flag">{flagged.map((f) => f.id).join(", ")}.</span>
    </>
  );
  return (
    <>
      {first}
      {second && (
        <>
          <br />
          {second}
        </>
      )}
    </>
  );
}

function ItemPicker({
  selected,
  setSelected,
  cards,
  flagged,
  levelOf,
  onClose,
}: {
  selected: string[];
  setSelected: (s: string[]) => void;
  cards: string[];
  flagged: string[];
  levelOf: Record<string, string | null>;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const onDown = (e: MouseEvent) => !ref.current?.contains(e.target as Node) && onClose();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("mousedown", onDown);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      window.removeEventListener("keydown", onKey);
    };
  }, [onClose]);
  const toggle = (id: string) => setSelected(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id]);
  const quick = [
    { label: "This cycle’s three", items: cards },
    { label: "Decline flags", items: flagged },
    { label: "All 12", items: Q12 },
    { label: "Clear", items: [] },
  ];
  const groups = [...LEVEL_ORDER.map((l) => ({ name: LEVEL_NAME[l], ids: Q12.filter((id) => levelOf[id] === l) })), { name: "Overall satisfaction", ids: ["Q00"] }];
  return (
    <div ref={ref} role="dialog" aria-label="Choose items" className="absolute left-0 top-full z-20 mt-2 w-[min(520px,90vw)] rounded-[10px] border border-line bg-surface p-4 shadow-lg">
      <div className="flex flex-wrap gap-2">
        {quick.map((q) => (
          <button key={q.label} type="button" onClick={() => setSelected(q.items)} className="press t-small cursor-pointer rounded-full border border-line px-3 py-1 hover:bg-soft">
            {q.label}
          </button>
        ))}
      </div>
      <div className="mt-4 space-y-3">
        {groups.map((g) => (
          <div key={g.name}>
            <p className="t-caption mb-1 text-muted">{g.name}</p>
            <div className="flex flex-wrap gap-1.5">
              {g.ids.map((id) => (
                <button
                  key={id}
                  type="button"
                  aria-pressed={selected.includes(id)}
                  onClick={() => toggle(id)}
                  className={`press t-small cursor-pointer rounded-full px-3 py-1 font-semibold ${selected.includes(id) ? "bg-ink text-white" : "border border-line hover:bg-soft"}`}
                >
                  {id}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

/** Survey overview: a read-only analytics view of this team's survey. At most 5 panels by default. No model call. */
export default function OverviewPage() {
  const { state } = useTeam();
  const results = useData(api.results);
  const scores = useData(api.scores);
  const [pair, setPair] = useState<number | null>(null);
  // View: the default items, or the saved favorite. Until the user picks one, a saved favorite opens first.
  // Changing items by hand makes an unsaved edit of that view.
  const favRaw = useSyncExternalStore(subscribeFav, readFavRaw, () => null);
  const fav = useMemo(() => parseFav(favRaw), [favRaw]);
  const [chosen, setChosen] = useState<"default" | "favorite" | null>(null);
  const mode = chosen ?? (fav ? "favorite" : "default");
  const autoOpened = chosen === null && Boolean(fav);
  const [edited, setEdited] = useState<string[] | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [picker, setPicker] = useState(false);

  const cards = (state?.cycle.step ?? 0) >= 1 ? results?.cards ?? [] : [];
  const flaggedNow = results?.items?.filter((i) => i.decline).map((i) => i.item_id) ?? [];
  const defaultItems = cards.length ? cards.map((c) => c.item_id) : flaggedNow;

  if (!scores || !results) return null;
  if (results.hidden) return <Empty title={results.hidden_message ?? ""} />;

  const years = scores.years;
  const shownYears = years.map((y, i) => ({ y, i })).filter(({ y, i }) => i > 0 && !y.hidden && !years[i - 1].hidden);
  const idx = pair ?? years.length - 1;
  const cur = years[idx];
  const prev = years[idx - 1];
  const isCurrent = idx === years.length - 1;
  const items = edited ?? (mode === "favorite" && fav ? fav.items : defaultItems);
  const itemRows = results.items ?? [];
  const byId = Object.fromEntries(itemRows.map((i) => [i.item_id, i]));
  const flagged = Q12.filter((id) => cur.items[id]?.decline).map((id) => ({ id, label: byId[id]?.label ?? id }));
  const isSaved = Boolean(fav) && JSON.stringify(fav!.items) === JSON.stringify(items);

  const levels = LEVEL_ORDER.map((l) => {
    const r = results.levels?.find((x) => x.level === l);
    return { level: l, mean: cur.levels[l], prev: prev?.levels[l] ?? null, change: isCurrent ? r?.change ?? null : null, hasFlag: Q12.some((id) => byId[id]?.level === l && cur.items[id]?.decline) };
  });
  const allMeans = levels.flatMap((l) => [l.mean, l.prev]).filter(Boolean).map(Number);
  const lo = Math.floor(Math.min(...allMeans) * 10) / 10 - 0.1;
  const hi = Math.ceil(Math.max(...allMeans) * 10) / 10 + 0.1;

  const showDefault = () => {
    setChosen("default");
    setEdited(null);
    setHint(null);
  };
  const showFavorite = () => {
    if (!fav) {
      setHint("No favorite yet. Pick the items you want, then Save as favorite.");
      return;
    }
    setChosen("favorite");
    setEdited(null);
    setHint(null);
  };
  const saveFav = () => {
    try {
      localStorage.setItem(FAV_KEY, JSON.stringify({ items, saved_at: state?.demo_today ?? "" }));
    } catch {}
    window.dispatchEvent(new Event(FAV_EVENT));
    setChosen("favorite");
    setEdited(null);
    setHint(null);
  };
  const banner = autoOpened
    ? { text: `Opened your favorite view: ${fav!.items.join(", ") || "no items"}, saved ${fav!.saved_at}.`, opened: true }
    : hint
      ? { text: hint, opened: false }
      : null;

  return (
    <div className="mx-auto w-full max-w-[1040px] space-y-6 pb-12">
      <header className="flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1">
          <p className="t-small font-semibold text-action">Survey overview · {year(cur.survey_id)}</p>
          <h1 className="mt-1 text-[2rem] font-bold leading-tight">{headline(years, idx, flagged)}</h1>
        </div>
        {shownYears.length > 0 && (
          <label className="flex items-center gap-3 text-muted">
            Compare
            <select value={idx} onChange={(e) => setPair(Number(e.target.value))} className="min-h-11 px-3 text-ink">
              {shownYears.map(({ y, i }) => (
                <option key={y.survey_id} value={i}>
                  {year(y.survey_id)} with {year(years[i - 1].survey_id)}
                </option>
              ))}
            </select>
          </label>
        )}
      </header>

      {banner && (
        <div className="flex flex-wrap items-center gap-3 rounded-[10px] bg-tint px-5 py-3" role="status">
          <span>{banner.text}</span>
          <span className="ml-auto flex gap-2">
            {banner.opened && (
              <button type="button" onClick={showDefault} className="press t-small cursor-pointer rounded-lg border border-action bg-surface px-3 py-1.5 font-semibold text-action">
                Show default
              </button>
            )}
            <button
              type="button"
              aria-label="Close"
              onClick={() => (banner.opened ? setChosen("favorite") : setHint(null))}
              className="cursor-pointer rounded-md px-2 text-muted hover:text-ink"
            >
              ×
            </button>
          </span>
        </div>
      )}

      {/* One-row view bar */}
      <Card className="flex flex-wrap items-center gap-3 px-4 py-3">
        <div className="flex rounded-lg bg-soft p-1" role="group" aria-label="View">
          {(["default", "favorite"] as const).map((v) => (
            <button
              key={v}
              type="button"
              aria-pressed={mode === v}
              onClick={v === "default" ? showDefault : showFavorite}
              className={`press cursor-pointer rounded-md px-4 py-1.5 ${mode === v ? "bg-surface font-semibold shadow-sm" : "text-ink"}`}
            >
              {v === "default" ? (
                "Default"
              ) : (
                <>
                  <span className="text-fall-bar">★</span> Favorite
                </>
              )}
            </button>
          ))}
        </div>
        <span className="hidden h-7 w-px bg-line md:block" aria-hidden />
        {items.map((id) => {
          const y = cur.items[id];
          return (
            <span key={id} className="t-small inline-flex items-center gap-1.5 rounded-full bg-ink py-1 pl-3 pr-1.5 font-semibold text-white">
              <span className="h-2 w-2 rounded-full" style={{ background: KIND_BAR[changeKind(y?.change, y?.decline)] }} aria-hidden />
              {id}
              <button type="button" aria-label={`Remove ${id}`} onClick={() => setEdited(items.filter((x) => x !== id))} className="cursor-pointer rounded-full px-1.5 hover:bg-white/20">
                ×
              </button>
            </span>
          );
        })}
        <div className="relative">
          <button type="button" onClick={() => setPicker(!picker)} aria-expanded={picker} className="press t-small cursor-pointer rounded-full border border-dashed border-action px-3 py-1.5 font-semibold text-action">
            + Add or change
          </button>
          {picker && <ItemPicker selected={items} setSelected={setEdited} cards={cards.map((c) => c.item_id)} flagged={flagged.map((f) => f.id)} levelOf={Object.fromEntries(itemRows.map((i) => [i.item_id, i.level]))} onClose={() => setPicker(false)} />}
        </div>
        <div className="ml-auto flex gap-2">
          {edited && (
            <button type="button" onClick={() => setEdited(null)} className="press t-small min-h-9 cursor-pointer rounded-lg border border-line px-3 hover:bg-soft">
              Undo changes
            </button>
          )}
          <button
            type="button"
            onClick={saveFav}
            className={`press t-small min-h-9 cursor-pointer rounded-lg border px-3 font-semibold ${isSaved ? "border-line text-muted" : "border-action text-action hover:bg-tint"}`}
          >
            {isSaved ? "★ Saved as favorite" : "☆ Save as favorite"}
          </button>
        </div>
      </Card>

      {/* 1. Key numbers */}
      <div className="grid gap-4 sm:grid-cols-2">
        <Tile label="Overall engagement">
          <p className="flex items-center gap-2">
            <span className="t-figure">{cur.overall}</span>
            <ChangeChip change={cur.overall_change} large />
          </p>
          <p className="t-small mt-2 flex items-center gap-2 text-muted">
            <Sparkline values={years.slice(0, idx + 1).map((y) => (y.hidden ? null : y.overall))} color="var(--rise-bar)" width={56} height={18} />
            {years.slice(0, idx + 1).map((y) => y.overall ?? "—").join(" → ")}
          </p>
        </Tile>
        <Tile label="Items with a decline flag" flag={flagged.length > 0}>
          <p>
            <span className={`t-figure ${flagged.length ? "text-flag" : ""}`}>{flagged.length}</span> <span className="ml-1">of 12</span>
          </p>
          <p className="t-small mt-2 text-muted">
            {flagged.length ? `${flagged.map((f) => `${f.id} fell ${unsigned(cur.items[f.id].change)}`).join(", ")} · flag at 0.15` : "Flag at 0.15"}
          </p>
        </Tile>
      </div>

      {/* 2. Your selected items: one chart, a line per item; point at a line for its details */}
      <Card className="p-6">
        <div className="mb-3 flex flex-wrap items-baseline gap-3">
          <h2 className="t-section">Your selected items ({items.length})</h2>
          <p className="t-small ml-auto text-muted">
            {mode === "favorite" ? "Your favorite view" : cards.length ? "Default · this cycle’s three" : "Default · decline flags"}
            {edited && " · changed, not saved"}
          </p>
        </div>
        {items.length ? (
          <MultiTrend
            label="Mean of each selected item by survey year"
            xs={years.slice(0, idx + 1).map((y) => year(y.survey_id))}
            series={items
              .filter((id) => byId[id])
              .map((id) => {
                const it = byId[id];
                const v = cur.items[id];
                const pick = cards.find((c) => c.item_id === id);
                return {
                  id,
                  label: it.label,
                  values: years.slice(0, idx + 1).map((y) => (y.hidden ? null : y.items[id]?.mean ?? null)),
                  detail: (
                    <>
                      <p className="flex items-center gap-2">
                        <span className="font-bold">{id}</span>
                        <span className="font-semibold">{it.label}</span>
                      </p>
                      <p className="t-caption text-muted">
                        {it.level ? LEVEL_NAME[it.level] : "Overall satisfaction"}
                        {pick && ` · picked this cycle as ${pick.role === "strength" ? "strength" : "opportunity"}`}
                      </p>
                      <p className="voice t-small mt-1.5 leading-snug">{it.text}</p>
                      {v && (
                        <p className="mt-2 flex items-center gap-2">
                          <span className="text-[1.25rem] font-bold">{v.mean}</span>
                          <ChangeChip change={v.change} decline={v.decline} />
                          <span className="t-caption ml-auto text-muted">{splitPercentile(v.percentile_text)[0]} pct.</span>
                        </p>
                      )}
                    </>
                  ),
                };
              })}
          />
        ) : (
          <Empty title="No items selected.">Use + Add or change to pick the items you want to watch.</Empty>
        )}
      </Card>

      {/* 5. Business results */}
      <Card className="p-6">
        <h2 className="t-section">Business results</h2>
        <div className="mt-1">
          <BizLegend note={scores.evidence_note} />
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {scores.kpis.map((k) => {
            const v = k.values.find((x) => x.period_id === cur.survey_id) ?? k.values[k.values.length - 1];
            const upto = k.values.slice(0, k.values.indexOf(v) + 1);
            return (
              <div key={k.metric_id} className="rounded-lg bg-soft p-4">
                <div className="flex items-center gap-2">
                  <p className="t-small text-muted">{k.label}</p>
                  {state?.goal?.metric_id === k.metric_id && (
                    <span className="ml-auto">
                      <Tag tone="green">Goal</Tag>
                    </span>
                  )}
                </div>
                <div className="mt-1 flex items-end gap-2">
                  <span className={`text-[1.625rem] font-semibold ${BIZ_TEXT[v.verdict ?? ""] ?? ""}`}>{v.value}</span>
                  <span className="ml-auto">
                    <Sparkline values={upto.map((x) => x.raw)} width={70} height={24} />
                  </span>
                </div>
                <p className="mt-1">
                  <BizChip change={v.change} verdict={v.verdict} />
                </p>
              </div>
            );
          })}
        </div>
      </Card>

      <details className="rounded-[10px] border border-line bg-surface">
        <summary className="flex flex-wrap items-center gap-3 px-6 py-4">
          <svg className="chev shrink-0 text-muted transition-transform" width="12" height="12" viewBox="0 0 12 12" aria-hidden>
            <path d="M4 2l4 4-4 4" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span className="t-panel">More charts</span>
          <span className="text-muted">· change by item, need levels, engagement over time</span>
        </summary>
        <div className="space-y-6 border-t border-line px-6 py-5">
      <div className="grid gap-4 lg:grid-cols-[1.15fr_1fr]">
        <Card className="p-6">
          <h2 className="t-section mb-3">Change since {prev ? year(prev.survey_id) : "the last survey"}, every item</h2>
          <DivergingBars rows={Q12.map((id) => ({ id, change: cur.items[id]?.change ?? "—", decline: Boolean(cur.items[id]?.decline) }))} />
          <ChangeLegend className="mt-3" />
        </Card>
        <Card className="p-6">
          <h2 className="t-section">The four need levels</h2>
          <p className="t-small mt-1 flex items-center gap-3 text-muted">
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full border-[1.5px] border-muted" aria-hidden /> {prev ? year(prev.survey_id) : ""}
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-ink" aria-hidden /> {year(cur.survey_id)}
            </span>
          </p>
          <table className="mt-4 w-full">
            <thead className="t-caption text-muted">
              <tr className="border-b border-line">
                <th className="pb-2 text-left font-normal">Level</th>
                <th className="pb-2 font-normal">
                  <span className="flex justify-between px-1">
                    <span>{lo.toFixed(1)}</span>
                    <span>{hi.toFixed(1)}</span>
                  </span>
                </th>
                <th className="pb-2 text-right font-normal">{year(cur.survey_id)}</th>
                <th className="pb-2 text-right font-normal">Change</th>
              </tr>
            </thead>
            <tbody>
              {levels.map((l) => (
                <tr key={l.level} className="border-b border-line last:border-0">
                  <td className="py-3.5 pr-3">
                    <span className="font-semibold">{LEVEL_NAME[l.level]}</span>{" "}
                    {l.hasFlag && <span className="t-small font-semibold text-flag">includes {Q12.filter((id) => byId[id]?.level === l.level && cur.items[id]?.decline).join(", ")}</span>}
                    <span className="t-caption block text-muted">{LEVEL_RANGE[l.level]}</span>
                  </td>
                  <td className="w-[34%] px-1">{l.mean && <DotPair mean={l.mean} prev={l.prev} lo={lo} hi={hi} kind={changeKind(l.change)} />}</td>
                  <td className="text-right text-[1.125rem] font-semibold">{l.mean}</td>
                  <td className="pl-2 text-right">{l.change ? <ChangeChip change={l.change} /> : <span className="t-small text-muted">—</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <Note>
            Scale zoomed to {lo.toFixed(1)}–{hi.toFixed(1)}. Gallup’s hierarchy: basic needs first, then contribution, teamwork and growth.
          </Note>
        </Card>
      </div>

          <h3 className="t-panel">Overall engagement over time</h3>
          <TrendChart
            points={years.map((y) => ({ x: year(y.survey_id), value: y.hidden ? null : y.overall, sub: y.hidden ? "hidden" : `n ${y.n}` }))}
            label="Overall engagement, mean of Q01 to Q12, by survey year"
          />
          <Note>Axis zoomed · does not start at 1</Note>
        </div>
      </details>

      <Note>One team only · no splits by people</Note>
    </div>
  );
}
