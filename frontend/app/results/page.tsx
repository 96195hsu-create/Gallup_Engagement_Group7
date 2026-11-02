"use client";

import { useState } from "react";
import { CycleClosedNote } from "@/components/ManageCycle";
import { ActionBar, BandPill, Button, ButtonLink, Card, ChangeChip, ChevronIcon, DraftLabel, Empty, Note, Page, PageHeader, Panel, QPill, TaskCard, TextLink } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api, type CardRow, type Carryover, type ItemRow, type Results } from "@/lib/api";
import { HREF, currentScreen } from "@/lib/flow";
import { LEVEL_NAME, LEVEL_ORDER, splitPercentile } from "@/lib/format";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

const roleName = (c: CardRow) => (c.role === "strength" ? "Strength" : "Opportunity");

function RolePill({ card }: { card: CardRow }) {
  return (
    <span
      className={`t-small inline-flex shrink-0 rounded-full px-2.5 py-0.5 font-semibold ${
        card.decline ? "bg-flag-bar text-white" : card.role === "strength" ? "bg-brand text-white" : "bg-chip text-ink"
      }`}
    >
      {roleName(card)}
    </span>
  );
}

/** One picked item. The strength gets a green frame, the flagged opportunity a red one; the rest a grey top edge. */
function PickCard({ card }: { card: CardRow }) {
  const [pct, band] = splitPercentile(card.percentile_text);
  const strength = card.role === "strength";
  const frame = card.decline ? "border-2 border-flag-bar bg-flag-row" : strength ? "border-2 border-brand bg-rise-bg/40" : "border border-line bg-surface";
  return (
    <article className={`flex flex-col overflow-hidden rounded-[10px] ${frame}`}>
      <span className={`h-1.5 ${card.decline ? "bg-flag-bar" : strength ? "bg-brand" : "bg-[#a3a5a3]"}`} aria-hidden />
      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-center gap-2">
          <RolePill card={card} />
          <span className="ml-auto font-bold">{card.item_id}</span>
        </div>
        <p className="voice mb-5 mt-3 text-[1.125rem] leading-snug">{card.text}</p>
        <div className="mt-auto flex items-end gap-3 border-t border-line pt-3">
          <span className="t-figure">{card.mean}</span>
          <span className="t-small leading-tight">
            <ChangeChip change={card.change} decline={card.decline} />
            <span className="mt-0.5 block">
              <BandPill text={pct} band={band} />
            </span>
          </span>
        </div>
        {/* Why this item (task 03 A7): the fixed CARD_FALLBACK line, or the model's text labelled AI draft */}
        <p className="t-caption mt-3 text-muted" title={card.why}>
          {card.why_source === "model" && (
            <span className="mr-1.5 align-middle">
              <DraftLabel />
            </span>
          )}
          <span className={card.why_source === "model" ? "line-clamp-3" : ""}>{card.why}</span>
        </p>
      </div>
    </article>
  );
}

/** Code-built wording for why each item was picked (ranking order: strength, lowest, second lowest). */
const PLACE = ["Best of 12", "Lowest of 12", "2nd lowest"];
function tieLine(c: CardRow) {
  if (!c.tied_with.length) return null;
  const rule = c.decided_by === "foundational" ? "Q01–Q06 win ties" : "lower number wins ties";
  return `Tied with ${c.tied_with.join(", ")} · ${rule}`;
}

/** Where a rank sits on 1–12 (1 = best, left). Position only; the number beside it is the value. */
function RankTrack({ rank, tone }: { rank: string | null; tone: string }) {
  if (!rank) return null;
  const left = ((Number(rank) - 1) / 11) * 100;
  return (
    <span className="relative block h-2 w-24 rounded-full bg-chip" aria-hidden>
      <span className="absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full" style={{ left: `${left}%`, background: tone }} />
    </span>
  );
}

/** Why these three: the three ranks side by side, so the picks can be compared at a glance. */
function WhyThese({ cards, explanation }: { cards: CardRow[]; explanation?: string | null }) {
  const flagged = cards.filter((c) => c.decline).map((c) => c.item_id);
  return (
    <details open className="mt-5 border-t border-line pt-4">
      <summary className="flex items-center gap-2 font-semibold text-action">
        <ChevronIcon />
        Why these three?
      </summary>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full">
          <thead className="t-caption text-left text-muted">
            <tr>
              <th className="pb-2 pr-3 font-normal">Pick</th>
              <th className="pb-2 pr-3 font-normal">Item</th>
              <th className="pb-2 pr-3 text-right font-normal">Score rank</th>
              <th className="pb-2 pr-3 text-right font-normal">Percentile rank</th>
              <th className="pb-2 pr-3 text-right font-normal">Combined</th>
              <th className="pb-2 font-normal">
                <span className="flex w-24 justify-between">
                  <span>1</span>
                  <span>12</span>
                </span>
              </th>
            </tr>
          </thead>
          <tbody>
            {cards.map((c, i) => {
              const tone = c.decline ? "var(--flag-bar)" : c.role === "strength" ? "var(--brand)" : "var(--ink)";
              const tie = tieLine(c);
              return (
                <tr key={c.item_id} className="border-t border-line align-middle">
                  <td className="py-2.5 pr-3">
                    <RolePill card={c} />
                  </td>
                  <td className="py-2.5 pr-3">
                    <span className="font-bold">{c.item_id}</span> {c.label}
                    <span className="t-caption block text-muted">
                      {PLACE[i]}
                      {tie && ` · ${tie}`}
                    </span>
                  </td>
                  <td className="py-2.5 pr-3 text-right tabular-nums">{c.rank_mean}</td>
                  <td className="py-2.5 pr-3 text-right tabular-nums">{c.rank_pct}</td>
                  <td className="py-2.5 pr-3 text-right text-[1.0625rem] font-bold tabular-nums">{c.combined}</td>
                  <td className="py-2.5">
                    <RankTrack rank={c.combined} tone={tone} />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="t-caption mt-2 text-muted">
        Rank 1 = best of 12. Combined = average of the two ranks. The goal{flagged.length ? " and the drops" : ""} never change the picks.
      </p>
      {explanation && (
        <p className="t-small mt-3 flex flex-wrap items-baseline gap-2">
          <DraftLabel />
          <span className="max-w-[80ch]">{explanation}</span>
        </p>
      )}
    </details>
  );
}

/** "Overall …" card that expands in place into all 12 items, grouped by level (ui_reference R). */
function AllItems({ items, overall, cards }: { items: ItemRow[]; overall: NonNullable<Results["overall"]>; cards: CardRow[] }) {
  const [open, setOpen] = useState(false);
  const role = (id: string) => cards.find((c) => c.item_id === id);
  const row = (it: ItemRow) => (
    <li key={it.item_id} className="grid grid-cols-[52px_1fr_auto_auto_auto] items-center gap-2 border-t border-line py-1.5">
      <QPill id={it.item_id} decline={it.decline} size="sm" />
      <span className="leading-tight">
        {it.label}
        {role(it.item_id) && <span className="t-caption block text-muted">{roleName(role(it.item_id)!)}</span>}
      </span>
      <span className="font-semibold">{it.mean}</span>
      <ChangeChip change={it.change} decline={it.decline} />
      <span className="text-right"><BandPill text={splitPercentile(it.percentile_text)[0]} band={splitPercentile(it.percentile_text)[1]} /></span>
    </li>
  );
  const group = (l: string) => (
    <div key={l}>
      <p className="t-small mb-1 mt-3 text-muted">{LEVEL_NAME[l]}</p>
      <ul>{items.filter((i) => i.level === l).map(row)}</ul>
    </div>
  );
  return (
    <Card className="p-6">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-[1.125rem] font-semibold">Overall {overall.mean}</span>
        <ChangeChip change={overall.change} />
        <BandPill text={splitPercentile(overall.percentile_text)[0]} band={splitPercentile(overall.percentile_text)[1]} />
        <span className="t-caption text-muted">Synthetic Benchmark</span>
        <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="ml-auto flex cursor-pointer items-center gap-1.5 font-semibold text-action">
          <ChevronIcon className={open ? "rotate-90" : ""} />
          {open ? "Hide the 12 items" : "Show all 12 items"}
        </button>
      </div>
      {open && (
        <div className="mt-2 grid gap-x-8 md:grid-cols-2">
          <div>{LEVEL_ORDER.slice(0, 2).map(group)}</div>
          <div>{LEVEL_ORDER.slice(2).map(group)}</div>
        </div>
      )}
      <Note>
        Change vs previous survey · Synthetic Benchmark · trends in <TextLink href="/scores">Score record</TextLink>
      </Note>
    </Card>
  );
}

/** Step 1 of 7 (SPEC steps 0 and 1): set the goal, read the three picks. */
const STATUS_TEXT: Record<string, string> = { not_started: "Not started", in_progress: "In progress", done: "Done" };
const CHOICE_TEXT: Record<Carryover["choice"], string> = { bring: "Bring into this cycle", close_with_reason: "Closed", decide_later: "Decide later" };

/** "Still open from Cycle n" (SPEC 5.2 Carry-over choice, 6.6 step 1): unfinished commitments of the last cycle.
 *  Nothing is brought until the manager chooses; "Bring" puts it in the kit's "Last time" and the meeting draft. */
function StillOpen() {
  const data = useData(api.carryovers);
  const { run, feedback, pending } = useAction();
  const [closing, setClosing] = useState<number | null>(null);
  const [reason, setReason] = useState("");
  const rows = data?.carryovers ?? [];
  if (!rows.length) return null;
  const choose = async (row: Carryover, choice: Carryover["choice"], why?: string) => {
    const r = await run("carryover_choice", { carryover_id: row.carryover_id, choice, reason: why });
    if (r?.ok) {
      setClosing(null);
      setReason("");
    }
  };
  return (
    <Panel
      title={`Still open from Cycle ${rows[0].from_cycle}`}
      aside={rows.some((r) => r.choice === "decide_later") && data?.editable ? <span className="t-small rounded-full bg-tint px-2.5 py-0.5 font-semibold text-action">Choose for each</span> : undefined}
    >
      <p className="t-small mb-3 text-muted">Unfinished commitments from the last cycle. Bring the ones the team still wants; nothing comes along until you choose.</p>
      <ul className="space-y-2">
        {rows.map((r) => (
          <li key={r.carryover_id} className="rounded-lg border border-line p-3">
            <p className="flex flex-wrap items-center gap-2">
              <QPill id={r.item_id} size="sm" />
              <span className="font-semibold">{r.text}</span>
              <span className="t-small text-muted">· {STATUS_TEXT[r.status] ?? r.status}</span>
            </p>
            <p className="t-small mt-1">
              Now: <span className="font-semibold">{CHOICE_TEXT[r.choice]}</span>
              {r.reason ? ` · ${r.reason}` : ""}
            </p>
            {data?.editable && (
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <Button variant={r.choice === "bring" ? "primary" : "outline"} busy={pending === "carryover_choice"} onClick={() => choose(r, "bring")}>
                  Bring it
                </Button>
                <Button variant="outline" onClick={() => setClosing(closing === r.carryover_id ? null : r.carryover_id)}>
                  Close it
                </Button>
                <Button variant="outline" onClick={() => choose(r, "decide_later")}>
                  Decide later
                </Button>
                {closing === r.carryover_id && (
                  <span className="flex flex-wrap items-center gap-2">
                    <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Why close it?" aria-label="Reason for closing" className="min-h-10 w-56 px-3" />
                    <Button variant="dark" onClick={() => choose(r, "close_with_reason", reason)}>
                      Close with this reason
                    </Button>
                  </span>
                )}
              </div>
            )}
          </li>
        ))}
      </ul>
      {feedback}
    </Panel>
  );
}

export default function ResultsPage() {
  const { state, m } = useTeam();
  const results = useData(api.results);
  const { run, feedback, pending } = useAction();
  const [metric, setMetric] = useState("");
  const [editing, setEditing] = useState(false); // "Change goal" opened the dropdown again
  const changing = Boolean(state?.goal && metric && metric !== state.goal.metric_id);
  const stopEditing = () => {
    setMetric("");
    setEditing(false);
  };

  async function changeGoal(same: boolean) {
    const r = await run("change_goal", { metric_id: metric, same_discussion: same });
    if (r?.ok) stopEditing();
  }
  const step = state?.cycle.step ?? 0;
  const now = currentScreen(state?.cycle.stage ?? 0);
  const cards = step >= 1 ? results?.cards ?? [] : [];
  const goalSet = Boolean(state?.goal);

  return (
    <Page
      bar={
        <ActionBar next={now > 2 ? "This step is done. Carry on where the cycle is." : "Pick the topics and get an agenda and questions"}>
          <ButtonLink href={now > 2 ? HREF[now] : "/kit"} variant="primary" icon="arrow">
            {now > 2 ? `Go to step ${now}` : "Plan the meeting"}
          </ButtonLink>
        </ActionBar>
      }
    >
      <PageHeader step={1} title="Read your results">
        Two things to do here, then move on.
      </PageHeader>
      <CycleClosedNote />

      {state?.new_survey_notice && (
        <p className="t-small rounded-lg bg-fall-bg px-4 py-3 text-fall" role="status">
          {state.new_survey_notice}
        </p>
      )}

      <StillOpen />

      <TaskCard n={1} title="Choose this cycle’s business goal" status={goalSet && !editing ? "done" : "now"}>
        {state?.goal && !editing ? (
          // Set: show the goal plainly, with one obvious way to change it.
          <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
            <p className="text-[1.25rem] font-semibold">{state.goal.label}</p>
            <p className="text-[1.0625rem]">
              Starting value <span className="font-bold">{state.goal.baseline ?? "—"}</span>
            </p>
            <Button variant="outline" onClick={() => setEditing(true)}>
              Change goal
            </Button>
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-4">
            <label className="flex flex-col gap-1">
              <span className="sr-only">Business goal</span>
              <select
                autoFocus={editing}
                value={metric || state?.goal?.metric_id || ""}
                onChange={(e) => setMetric(e.target.value)}
                className="min-h-12 min-w-[280px] border-2 border-brand px-4 text-[1.0625rem] font-semibold"
              >
                <option value="">Choose a metric…</option>
                {/* SPEC v1.7 2.2: all eight metrics; ones without data are grey and can't be chosen (AGENTS rule 5 exception) */}
                {state?.metrics.map((k) => (
                  <option key={k.metric_id} value={k.metric_id} disabled={!k.available}>
                    {k.available ? k.label : `${k.label} — ${k.note}`}
                  </option>
                ))}
              </select>
            </label>
            {!goalSet && (
              <Button variant="outline" busy={pending === "set_goal"} busyLabel="Setting goal…" onClick={() => run("set_goal", { metric_id: metric || null })}>
                Set goal
              </Button>
            )}
            {editing && (
              <button type="button" onClick={stopEditing} className="cursor-pointer text-muted underline hover:text-ink">
                Cancel, keep {state?.goal?.label.toLowerCase()}
              </button>
            )}
          </div>
        )}
        {editing && !changing && <p className="t-small mt-3 text-muted">Pick a different metric.</p>}
        {changing && (
          <div className="settle mt-4 rounded-lg border border-line bg-soft p-4" role="group" aria-label="Change goal">
            <p>{m("SAME_DISCUSSION_QUESTION")}</p>
            <div className="mt-3 flex flex-wrap gap-3">
              <Button variant="outline" busy={pending === "change_goal"} busyLabel="Changing…" onClick={() => changeGoal(true)}>
                Yes, same discussion
              </Button>
              <Button busy={pending === "change_goal"} busyLabel="Changing…" onClick={() => changeGoal(false)}>
                No, start a new cycle
              </Button>
            </div>
          </div>
        )}
        <Note>The goal doesn’t change the picks.</Note>
        {feedback}
      </TaskCard>

      <TaskCard n={2} title="Read the three items to talk about" status={goalSet ? "now" : "todo"}>
        {results?.hidden && <Empty title={results.hidden_message ?? ""} />}
        {results && !results.hidden && cards.length === 0 && (
          <Empty title="The three items appear after you set the goal.">One strength and two opportunities, picked by code from this team’s results.</Empty>
        )}
        {cards.length > 0 && (
          <>
            <div className="grid gap-4 md:grid-cols-3">
              {cards.map((c) => (
                <PickCard key={c.item_id} card={c} />
              ))}
            </div>
            <WhyThese cards={cards} explanation={results?.explanation} />
          </>
        )}
      </TaskCard>

      {results?.overall && results.items && <AllItems items={results.items} overall={results.overall} cards={cards} />}
    </Page>
  );
}
