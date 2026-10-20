"use client";

import { useEffect, useState } from "react";
import { DivergingBars, DotPair, TrendChart } from "@/components/charts";
import { ScoreHeatmap } from "@/components/ScoreHeatmap";
import { TrendLines } from "@/components/TrendLines";
import { BandPill, BIZ_TEXT, BizChip, BizLegend, Card, ChangeChip, ChangeLegend, Empty, Note, Sparkline, Tag } from "@/components/ui";
import { api, type Scores } from "@/lib/api";
import { changeKind, LEVEL_NAME, LEVEL_ORDER, LEVEL_RANGE, splitPercentile, unsigned, year } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

// Favourite view: item codes (and chart names) only, never data. Stored per team in the back end table
// team_view_prefs (SPEC v1.5 3.1, task 03 A5). It changes only after the manager confirms Save or Reset.
const question = (text: string) => text.replace(/\s*\(buttons:.*\)\s*$/, ""); // the SPEC text notes its buttons

const Q12 = Array.from({ length: 12 }, (_, i) => `Q${String(i + 1).padStart(2, "0")}`);

// How the selected items are drawn (saved with the Favourite as a chart code). Heatmap is the default.
type Style = "items_heatmap" | "items_line";
const STYLES: { key: Style; icon: string; name: string; tip: string }[] = [
  {
    key: "items_heatmap",
    icon: "▦",
    name: "Heatmap",
    tip: "every item and year at a glance",
  },
  {
    key: "items_line",
    icon: "〰",
    name: "Line chart",
    tip: "compare how a few items moved",
  },
];
// The charts the manager can show together on this page, at most maxCharts at once (SPEC 6.4 view names).
type ViewKey = "selected_items" | "change_by_item" | "need_levels" | "cross_period_trends";
const VIEWS: { key: ViewKey; name: string }[] = [
  { key: "selected_items", name: "Selected items" },
  { key: "change_by_item", name: "Change by item" },
  { key: "need_levels", name: "Need levels" },
  { key: "cross_period_trends", name: "Overall engagement" },
];
const styleOf = (charts: string[]): Style => STYLES.find((st) => charts.includes(st.key))?.key ?? "items_heatmap";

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
  const second =
    flagged.length === 0 ? null : flagged.length === 1 ? (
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
  style,
  setStyle,
  lineMax,
  views,
  setViews,
  maxCharts,
  cards,
  flagged,
  levelOf,
  onClose,
}: {
  selected: string[];
  setSelected: (s: string[]) => void;
  style: Style;
  setStyle: (s: Style) => void;
  lineMax: number;
  views: ViewKey[];
  setViews: (v: ViewKey[]) => void;
  maxCharts: number;
  cards: string[];
  flagged: string[];
  levelOf: Record<string, string | null>;
  onClose: () => void;
}) {
  const [full, setFull] = useState(false); // a 6th item was refused in line-chart mode
  const [tooMany, setTooMany] = useState(false); // a 4th chart was refused
  const toggleView = (k: ViewKey) => {
    if (views.includes(k)) return (setViews(views.filter((v) => v !== k)), setTooMany(false));
    if (views.length >= maxCharts) return setTooMany(true);
    setViews(VIEWS.map((v) => v.key).filter((v) => v === k || views.includes(v)));
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  const line = style === "items_line";
  const toggle = (id: string) => {
    if (selected.includes(id)) return (setSelected(selected.filter((x) => x !== id)), setFull(false));
    if (line && selected.length >= lineMax) return setFull(true);
    setSelected([...selected, id]);
  };
  const quick = [
    ...(cards.length ? [{ label: "This cycle’s three", items: cards }] : []),
    ...(flagged.length ? [{ label: "Decline flags", items: flagged }] : []),
    ...(line
      ? []
      : [
          { label: "All 12", items: Q12 },
          { label: "All 12 + Overall", items: [...Q12, "Q00"] },
        ]),
    { label: "Clear", items: [] },
  ];
  const same = (a: string[]) => a.length === selected.length && a.every((x) => selected.includes(x));
  const groups = [
    ...LEVEL_ORDER.map((l) => ({
      name: LEVEL_NAME[l],
      ids: Q12.filter((id) => levelOf[id] === l),
    })),
    { name: "Overall", ids: ["Q00"] },
  ];
  return (
    <div role="group" aria-label="Choose items and chart" className="settle mb-4 rounded-lg bg-soft px-3 py-2.5">
      <div className="flex flex-wrap items-center gap-1.5 border-b border-line pb-2">
        <span className="t-caption mr-1 text-muted">
          Charts · {views.length} of {maxCharts}
        </span>
        {VIEWS.map((v) => (
          <button
            key={v.key}
            type="button"
            aria-pressed={views.includes(v.key)}
            onClick={() => toggleView(v.key)}
            className={`press t-caption cursor-pointer rounded-full border px-2.5 py-0.5 ${views.includes(v.key) ? "border-ink bg-ink font-semibold text-white" : "border-line bg-surface hover:bg-chip"}`}
          >
            {views.includes(v.key) ? "✓ " : "+ "}
            {v.name}
          </button>
        ))}
        {tooMany && (
          <span className="t-caption ml-1 font-semibold text-fall" role="status">
            Up to {maxCharts} charts at once. Remove one first.
          </span>
        )}
        <button
          type="button"
          onClick={onClose}
          className="press t-caption ml-auto cursor-pointer rounded-md px-2.5 py-0.5 font-semibold text-action hover:bg-tint"
        >
          Done
        </button>
      </div>
      {views.includes("selected_items") && (
        <div className="flex flex-wrap items-center gap-1.5 border-b border-line py-2">
          <span className="t-caption mr-1 text-muted">Selected items as</span>
          {STYLES.map((st) => (
            <button
              key={st.key}
              type="button"
              aria-pressed={style === st.key}
              onClick={() => (setStyle(st.key), setFull(false))}
              title={st.tip}
              className={`press t-caption cursor-pointer rounded-full border px-2.5 py-0.5 ${style === st.key ? "border-action bg-tint font-semibold text-action" : "border-line bg-surface hover:bg-chip"}`}
            >
              <span aria-hidden>{st.icon}</span> {st.name}
              {st.key === "items_line" && <span className="text-muted"> · up to {lineMax}</span>}
            </button>
          ))}
          <span className="t-caption text-muted">— {STYLES.find((st) => st.key === style)!.tip}</span>
        </div>
      )}
      <div className="mt-2 flex flex-wrap items-center gap-1.5">
        <span className="t-caption mr-1 text-muted">Quick pick</span>
        {quick.map((q) => (
          <button
            key={q.label}
            type="button"
            aria-pressed={q.items.length > 0 && same(q.items)}
            onClick={() => setSelected(q.items)}
            className={`press t-caption cursor-pointer rounded-full border px-2.5 py-0.5 ${q.items.length > 0 && same(q.items) ? "border-action bg-tint font-semibold text-action" : "border-line bg-surface hover:bg-chip"}`}
          >
            {q.label}
          </button>
        ))}
        {full && (
          <span className="t-caption ml-2 font-semibold text-fall" role="status">
            A line chart compares up to {lineMax} items. Remove one first, or use the heatmap to see more.
          </span>
        )}
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5">
        {groups.map((g) => (
          <div key={g.name} className="flex items-center gap-0.5">
            <span className="t-caption mr-1 text-muted">{g.name}</span>
            {g.ids.map((id) => (
              <button
                key={id}
                type="button"
                aria-pressed={selected.includes(id)}
                onClick={() => toggle(id)}
                className={`press t-caption cursor-pointer rounded-full border px-1.5 py-0.5 font-semibold ${selected.includes(id) ? "border-ink bg-ink text-white" : "border-line bg-surface hover:bg-chip"}`}
              >
                {id}
              </button>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

/** Survey overview: a read-only analytics view of this team's survey. At most 5 panels by default. No model call.
 *  Keyed by team, so switching teams starts from that team's Favourite view (or Default). */
export default function OverviewPage() {
  const { teamId } = useTeam();
  return <Overview key={teamId} />;
}

function Overview() {
  const { state, teamId, refresh, m, lineMax, maxCharts } = useTeam();
  const results = useData(api.results);
  const scores = useData(api.scores);
  const saved = useData(api.view);
  const [pair, setPair] = useState<number | null>(null);
  // View: the default items, or the team's Favourite. Until the manager picks one, a saved Favourite opens first.
  // Changing items by hand makes an unsaved edit of that view.
  const fav = saved?.favourite ?? null;
  const [chosen, setChosen] = useState<"default" | "favorite" | null>(null);
  const mode = chosen ?? (fav ? "favorite" : "default");
  const autoOpened = chosen === null && Boolean(fav);
  const [edited, setEdited] = useState<string[] | null>(null);
  const [editedStyle, setEditedStyle] = useState<Style | null>(null);
  const [editedLevels, setEditedLevels] = useState<boolean | null>(null);
  const [editedViews, setEditedViews] = useState<ViewKey[] | null>(null);
  const [trimmed, setTrimmed] = useState<string[] | null>(null); // items dropped when switching to a line chart
  const [hint, setHint] = useState<string | null>(null);
  const [confirm, setConfirm] = useState<"save" | "reset" | null>(null);
  const [picker, setPicker] = useState(false);

  const cards = (state?.cycle.step ?? 0) >= 1 ? (results?.cards ?? []) : [];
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
  const flagged = Q12.filter((id) => cur.items[id]?.decline).map((id) => ({
    id,
    label: byId[id]?.label ?? id,
  }));
  const base = mode === "favorite" && fav ? fav.charts : [];
  const style = editedStyle ?? styleOf(base);
  const levelsLine = editedLevels ?? base.includes("need_levels_line");
  const savedViews = VIEWS.map((v) => v.key).filter((k) => base.includes(k));
  const views = editedViews ?? (savedViews.length ? savedViews : (["selected_items"] as ViewKey[]));
  const charts = [style, ...views, ...(levelsLine ? ["need_levels_line"] : [])];
  const changed = edited !== null || editedStyle !== null || editedLevels !== null || editedViews !== null;
  const view = changed ? "custom" : mode;
  const isSaved = Boolean(fav) && !changed && JSON.stringify([fav!.items, fav!.charts]) === JSON.stringify([items, base]);
  const undo = () => {
    setEdited(null);
    setEditedStyle(null);
    setEditedLevels(null);
    setEditedViews(null);
    setTrimmed(null);
  };
  // A line chart compares at most lineMax items: switching keeps the first ones and says which were left out.
  const pickStyle = (st: Style) => {
    setEditedStyle(st);
    if (st === "items_line" && items.length > lineMax) {
      setTrimmed(items.slice(lineMax));
      setEdited(items.slice(0, lineMax));
    } else setTrimmed(null);
  };

  const levels = LEVEL_ORDER.map((l) => {
    const r = results.levels?.find((x) => x.level === l);
    return {
      level: l,
      mean: cur.levels[l],
      prev: prev?.levels[l] ?? null,
      change: isCurrent ? (r?.change ?? null) : null,
      hasFlag: Q12.some((id) => byId[id]?.level === l && cur.items[id]?.decline),
    };
  });
  const allMeans = levels
    .flatMap((l) => [l.mean, l.prev])
    .filter(Boolean)
    .map(Number);
  const lo = Math.floor(Math.min(...allMeans) * 10) / 10 - 0.1;
  const hi = Math.ceil(Math.max(...allMeans) * 10) / 10 + 0.1;

  const showDefault = () => {
    setChosen("default");
    undo();
    setHint(null);
  };
  const showFavorite = () => {
    if (!fav) {
      setHint("No favorite yet. Pick the items you want, then Save as favorite.");
      return;
    }
    setChosen("favorite");
    undo();
    setHint(null);
  };
  // Only these two write the preference, and only from the confirm dialog's Save / Reset button.
  const doSave = async () => {
    await api.saveView(teamId, { items, charts });
    await refresh();
    setChosen("favorite");
    undo();
    setHint(null);
    setConfirm(null);
  };
  const doReset = async () => {
    await api.resetView(teamId);
    await refresh();
    setChosen("default");
    undo();
    setHint(null);
    setConfirm(null);
  };
  const xs = years.slice(0, idx + 1).map((y) => year(y.survey_id));
  const remove = (id: string) => setEdited(items.filter((x) => x !== id));
  const itemSeries = items
    .filter((id) => byId[id])
    .map((id) => {
      const it = byId[id];
      const v = cur.items[id];
      const pick = cards.find((c) => c.item_id === id);
      return {
        id,
        label: it.label,
        values: years.slice(0, idx + 1).map((y) => (y.hidden ? null : (y.items[id]?.mean ?? null))),
        detail: (
          <div className="flex flex-wrap items-start gap-x-6 gap-y-1">
            <div className="min-w-0 flex-1">
              <p className="t-small">
                <span className="font-bold">{id}</span> <span className="font-semibold">{it.label}</span>
                <span className="text-muted">
                  {" "}
                  · {it.level ? LEVEL_NAME[it.level] : "Overall satisfaction"}
                  {pick && ` · ${pick.role === "strength" ? "strength" : "opportunity"} this cycle`}
                </span>
              </p>
              <p className="voice t-small mt-0.5 truncate">{it.text}</p>
            </div>
            {v && (
              <p className="flex items-center gap-2">
                <span className="text-[1.125rem] font-bold">{v.mean}</span>
                <ChangeChip change={v.change} decline={v.decline} />
                <BandPill text={splitPercentile(v.percentile_text)[0]} band={splitPercentile(v.percentile_text)[1]} />
              </p>
            )}
          </div>
        ),
      };
    });

  const banner = autoOpened
    ? {
        text: `Opened this team's favorite view: ${fav!.items.join(", ") || "no items"}.`,
        opened: true,
      }
    : hint
      ? { text: hint, opened: false }
      : null;

  return (
    <div className="mx-auto w-full max-w-[1040px] space-y-6 pb-12">
      <header className="flex flex-wrap items-end gap-4">
        <div className="min-w-0 flex-1">
          <p className="t-small font-semibold text-action">Survey overview · {year(cur.survey_id)}</p>
          <h1 className="mt-1 text-[1.75rem] font-bold leading-tight">{headline(years, idx, flagged)}</h1>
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
              <button
                type="button"
                onClick={showDefault}
                className="press t-small cursor-pointer rounded-lg border border-action bg-surface px-3 py-1.5 font-semibold text-action"
              >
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

      {/* 1. Key numbers */}
      <div className="grid gap-4 sm:grid-cols-2">
        <Tile label="Overall engagement">
          <p className="flex items-center gap-2">
            <span className="t-figure">{cur.overall}</span>
            <ChangeChip change={cur.overall_change} large />
          </p>
          <p className="t-small mt-2 flex items-center gap-2 text-muted">
            <Sparkline values={years.slice(0, idx + 1).map((y) => (y.hidden ? null : y.overall))} color="var(--rise-bar)" width={56} height={18} />
            {years
              .slice(0, idx + 1)
              .map((y) => y.overall ?? "—")
              .join(" → ")}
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

      {/* 2. Your selected items: view controls, one chart, and the item list in one card */}
      <Card className="p-6">
        <div className="flex flex-wrap items-baseline gap-3">
          <h2 className="t-section">Your charts</h2>
          <p className="t-small text-muted">
            {view === "custom"
              ? "Your own choice · not saved yet"
              : view === "favorite"
                ? "Saved favorite for this team"
                : cards.length
                  ? "This cycle’s three picked items"
                  : "Items with a decline flag"}
          </p>
        </div>

        <div className={`mt-3 flex flex-wrap items-center gap-2 ${picker ? "mb-3" : "mb-5 border-b border-line pb-4"}`}>
          <div className="flex rounded-lg bg-soft p-1" role="group" aria-label="View">
            {(["default", "favorite", "custom"] as const)
              .filter((v) => v !== "custom" || view === "custom")
              .map((v) => (
                <button
                  key={v}
                  type="button"
                  aria-pressed={view === v}
                  onClick={v === "default" ? showDefault : v === "favorite" ? showFavorite : undefined}
                  className={`press t-small cursor-pointer rounded-md px-3 py-1 ${view === v ? "bg-surface font-semibold shadow-sm" : "text-muted hover:text-ink"}`}
                >
                  {v === "default" ? (
                    "Default"
                  ) : v === "favorite" ? (
                    <>
                      <span className="text-fall-bar">★</span> Favorite
                    </>
                  ) : (
                    "Custom"
                  )}
                </button>
              ))}
          </div>
          <button
            type="button"
            onClick={() => setPicker(!picker)}
            aria-expanded={picker}
            className={`press t-small min-h-8 cursor-pointer rounded-lg border px-3 font-semibold ${picker ? "border-action bg-tint text-action" : "border-line hover:bg-soft"}`}
          >
            <span aria-hidden>{STYLES.find((st) => st.key === style)!.icon}</span> Items &amp; chart {picker ? "▴" : "▾"}
          </button>
          <div className="ml-auto flex gap-2">
            {changed && (
              <button type="button" onClick={undo} className="press t-small min-h-8 cursor-pointer rounded-lg border border-line px-3 hover:bg-soft">
                Undo changes
              </button>
            )}
            {fav && (
              <button
                type="button"
                onClick={() => setConfirm("reset")}
                className="press t-small min-h-8 cursor-pointer rounded-lg border border-line px-3 hover:bg-soft"
              >
                Reset to Default
              </button>
            )}
            <button
              type="button"
              onClick={() => (isSaved ? undefined : setConfirm("save"))}
              className={`press t-small min-h-8 cursor-pointer rounded-lg border px-3 font-semibold ${isSaved ? "border-line text-muted" : "border-action text-action hover:bg-tint"}`}
            >
              {isSaved ? "★ Saved as favorite" : "☆ Save as favorite"}
            </button>
          </div>
        </div>

        {picker && (
          <ItemPicker
            selected={items}
            setSelected={(s) => (setEdited(s), setTrimmed(null))}
            style={style}
            setStyle={pickStyle}
            lineMax={lineMax}
            views={views}
            setViews={setEditedViews}
            maxCharts={maxCharts}
            cards={cards.map((c) => c.item_id)}
            flagged={flagged.map((f) => f.id)}
            levelOf={Object.fromEntries(itemRows.map((i) => [i.item_id, i.level]))}
            onClose={() => setPicker(false)}
          />
        )}

        {/* SPEC 6.4: Save / Reset ask first (CONFIRM_SAVE_DEFAULT / CONFIRM_RESET_DEFAULT); nothing changes until confirmed */}
        {confirm && (
          <div
            role="dialog"
            aria-label={confirm === "save" ? "Save favorite view" : "Reset to Default view"}
            className="settle mb-5 flex flex-wrap items-center gap-3 rounded-lg border border-line bg-soft px-4 py-3"
          >
            <p className="flex-1">{question(m(confirm === "save" ? "CONFIRM_SAVE_DEFAULT" : "CONFIRM_RESET_DEFAULT"))}</p>
            <button
              type="button"
              onClick={() => setConfirm(null)}
              className="press t-small min-h-8 cursor-pointer rounded-lg border border-line bg-surface px-3 hover:bg-soft"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={confirm === "save" ? doSave : doReset}
              className="press t-small min-h-8 cursor-pointer rounded-lg border border-action bg-surface px-3 font-semibold text-action hover:bg-tint"
            >
              {confirm === "save" ? "Save" : "Reset"}
            </button>
          </div>
        )}

        <div className="space-y-6">
          {views.includes("selected_items") && (
            <section className="border-t border-line pt-5 first:border-0 first:pt-0">
              <h3 className="t-panel mb-3">Selected items ({items.length})</h3>
              {trimmed && (
                <p className="t-small mb-3 rounded-lg bg-fall-bg px-4 py-2 text-fall" role="status">
                  A line chart compares up to {lineMax} items, so {trimmed.join(", ")} {trimmed.length > 1 ? "are" : "is"} left out.{" "}
                  <button
                    type="button"
                    onClick={() => (setEditedStyle("items_heatmap"), setEdited([...items, ...trimmed]), setTrimmed(null))}
                    className="cursor-pointer font-semibold underline"
                  >
                    Use the heatmap for all {items.length + trimmed.length}
                  </button>
                </p>
              )}
              {items.length ? (
                style === "items_line" ? (
                  <TrendLines label="Mean of each selected item by survey year" xs={xs} onRemove={remove} series={itemSeries.slice(0, lineMax)} />
                ) : (
                  <ScoreHeatmap label="Mean of each selected item by survey year" xs={xs} onRemove={remove} series={itemSeries} />
                )
              ) : (
                <Empty title="No items selected.">Use Items &amp; chart to pick the items you want to watch.</Empty>
              )}
              {!picker && style === "items_heatmap" && (
                <p className="t-caption mt-2 text-muted">
                  Tip:{" "}
                  <button type="button" onClick={() => setPicker(true)} className="cursor-pointer font-semibold text-action hover:underline">
                    Items &amp; chart
                  </button>{" "}
                  also shows these as a line chart (up to {lineMax} items), and adds up to {maxCharts} charts such as change by item, need levels or overall
                  engagement.
                </p>
              )}
            </section>
          )}
          {views.includes("change_by_item") && (
            <section className="border-t border-line pt-5 first:border-0 first:pt-0">
              <h3 className="t-panel mb-3">Change since {prev ? year(prev.survey_id) : "the last survey"}, every item</h3>

              <DivergingBars
                rows={Q12.map((id) => ({
                  id,
                  change: cur.items[id]?.change ?? "—",
                  decline: Boolean(cur.items[id]?.decline),
                }))}
              />
              <ChangeLegend className="mt-3" />
            </section>
          )}
          {views.includes("need_levels") && (
            <section className="border-t border-line pt-5 first:border-0 first:pt-0">
              <div className="flex flex-wrap items-center gap-3">
                <h3 className="t-panel">The four need levels</h3>
                <div className="ml-auto flex rounded-lg bg-soft p-1" role="group" aria-label="Need levels chart">
                  {[
                    { on: false, name: "Table" },
                    { on: true, name: "Line chart" },
                  ].map((o) => (
                    <button
                      key={o.name}
                      type="button"
                      aria-pressed={levelsLine === o.on}
                      onClick={() => setEditedLevels(o.on)}
                      className={`press t-caption cursor-pointer rounded-md px-2.5 py-0.5 ${levelsLine === o.on ? "bg-surface font-semibold shadow-sm" : "text-muted hover:text-ink"}`}
                    >
                      {o.name}
                    </button>
                  ))}
                </div>
              </div>
              {levelsLine ? (
                <div className="mt-4">
                  <TrendLines
                    label="Mean of each need level by survey year"
                    xs={xs}
                    series={LEVEL_ORDER.map((l) => {
                      const lv = levels.find((x) => x.level === l)!;
                      return {
                        id: LEVEL_NAME[l],
                        label: LEVEL_RANGE[l],
                        values: years.slice(0, idx + 1).map((y) => (y.hidden ? null : (y.levels[l] ?? null))),
                        detail: (
                          <p className="t-small flex flex-wrap items-center gap-2">
                            <span className="font-semibold">{LEVEL_NAME[l]}</span>
                            <span className="text-muted">{LEVEL_RANGE[l]}</span>
                            <span className="ml-auto text-[1.125rem] font-bold">{lv.mean}</span>
                            {lv.change && <ChangeChip change={lv.change} />}
                            {lv.hasFlag && <span className="font-semibold text-flag">includes a decline flag</span>}
                          </p>
                        ),
                      };
                    })}
                  />
                  <Note>Gallup’s hierarchy: basic needs first, then contribution, teamwork and growth.</Note>
                </div>
              ) : (
                <>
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
                            {l.hasFlag && (
                              <span className="t-small font-semibold text-flag">
                                includes {Q12.filter((id) => byId[id]?.level === l.level && cur.items[id]?.decline).join(", ")}
                              </span>
                            )}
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
                </>
              )}
            </section>
          )}
          {views.includes("cross_period_trends") && (
            <section className="border-t border-line pt-5 first:border-0 first:pt-0">
              <h3 className="t-panel mb-3">Overall engagement over time</h3>
              <TrendChart
                points={years.map((y) => ({
                  x: year(y.survey_id),
                  value: y.hidden ? null : y.overall,
                  sub: y.hidden ? "hidden" : `n ${y.n}`,
                }))}
                label="Overall engagement, mean of Q01 to Q12, by survey year"
              />
              <Note>Axis zoomed · does not start at 1</Note>
            </section>
          )}
          {!views.length && <Empty title="No charts chosen.">Use Items &amp; chart to add up to {maxCharts} charts.</Empty>}
        </div>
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
                  <span className={`text-[1.375rem] font-semibold ${BIZ_TEXT[v.verdict ?? ""] ?? ""}`}>{v.value}</span>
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

      <Note>One team only · no splits by people · percentiles are a Synthetic Benchmark</Note>
    </div>
  );
}
