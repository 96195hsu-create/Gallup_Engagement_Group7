"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { RemindMe } from "@/components/ComeBack";
import { formatDate } from "@/components/DateField";
import { ArrowIcon, CheckIcon, Empty, QPill, Ring, StatusStepper, TextLink } from "@/components/ui";
import { TeamScore } from "@/components/TeamScore";
import { useAction } from "@/components/useAction";
import { api, type History } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

/** What a finished cycle left behind (user 2026-11-30, OPEN_ITEMS #106): what the team promised and did, what the team
 *  said, what it worked on, and every cycle so far. Records only: it counts and quotes, and never says whether an
 *  action worked (the next survey is named, no score is guessed). */
export default function DonePage() {
  return (
    <Suspense fallback={null}>
      <Done />
    </Suspense>
  );
}

type Cycle = History["cycles"][number];
const doneOf = (c: Cycle) => (c.commitments ?? []).filter((x) => x.tracked === "done").length;
const STATUS: Record<string, string> = { not_started: "Not started", in_progress: "In progress", done: "Done" };

function Answer({ ask, answer }: { ask: string; answer?: string }) {
  return (
    <p className="flex items-center justify-between gap-3">
      <span>{ask}</span>
      <TeamScore text={answer} />
    </p>
  );
}

function Done() {
  const { state } = useTeam();
  const history = useData(api.history);
  const { run, feedback } = useAction();
  const asked = Number(useSearchParams().get("cycle"));
  if (!history || !state) return null;
  const closed = history.cycles.filter((c) => c.status === "closed");
  const cycle = closed.find((c) => c.cycle_id === asked) ?? (asked ? undefined : closed[0]);
  if (!cycle)
    return (
      <div className="mx-auto w-full max-w-[1120px] pb-12">
        <Empty title="No finished cycle yet.">
          <TextLink href="/">Go to Home</TextLink>
        </Empty>
      </div>
    );
  const promised = cycle.commitments ?? [];
  const done = doneOf(cycle);
  const left = promised.some((x) => x.can_update && x.tracked !== "done");
  const started = promised.filter((x) => x.tracked === "in_progress").length;
  const focus = cycle.meeting?.focus_items ?? [];
  const path = [...closed].reverse().filter((c) => (c.commitments ?? []).length);
  const all = path.reduce((n, c) => n + (c.commitments ?? []).length, 0);
  const kept = path.reduce((n, c) => n + doneOf(c), 0);
  return (
    <div className="mx-auto w-full max-w-[1120px] space-y-3 pb-4">
      <section className="overflow-hidden rounded-[10px] border border-line bg-surface">
        <div className="flex items-center gap-5 bg-bar px-8 py-5 text-white">
          <span className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-brand ring-[6px] ring-white/15">
            <CheckIcon size={30} />
          </span>
          <div>
            <h1 className="text-[2rem] font-bold leading-[1.1] tracking-tight md:text-[2.5rem]">Cycle {cycle.cycle_number} finished</h1>
            <p className="mt-1 text-[1.1875rem]">
              {cycle.label} · {formatDate(cycle.started_on)} – {cycle.closed_on ? formatDate(cycle.closed_on) : ""}
            </p>
          </div>
        </div>

        <div className="grid divide-y divide-line lg:grid-cols-[0.8fr_1.6fr] lg:divide-x lg:divide-y-0">
          <div className="space-y-5 px-8 py-5">
            <div>
              <h2 className="text-[1.0625rem] font-semibold">What we promised</h2>
              {promised.length ? (
                <div className="mt-3 flex items-center gap-5">
                  <Ring done={done} partly={started} total={promised.length} size={96} />
                  <p className={`text-[2rem] font-bold ${done ? "text-rise" : ""}`}>done</p>
                </div>
              ) : (
                <p className="mt-3">No commitments recorded</p>
              )}
            </div>
            <div>
              <h2 className="text-[1.0625rem] font-semibold">What the team said</h2>
              {cycle.review ? (
                <div className="mt-3 space-y-2">
                  <Answer ask="Did we do it?" answer={cycle.review.answer_did_we_do_it} />
                  <Answer ask="Did it help?" answer={cycle.review.answer_did_it_help} />
                </div>
              ) : (
                <p className="mt-3">No review recorded</p>
              )}
            </div>
          </div>
          <div className="px-8 py-5">
            <h2 className="text-[1.0625rem] font-semibold">What we worked on</h2>
            {/* finished after the cycle ended? The status moves on; the one the team confirmed stays beside it (#107) */}
            <ul className="mt-2 divide-y divide-line">
              {promised.map((x) => (
                <li key={x.commitment_id} className="flex flex-wrap items-center gap-x-3 gap-y-2 py-2">
                  <QPill id={x.item_id} />
                  <span className="min-w-[10rem] flex-1">
                    <span className="block font-semibold">{x.text}</span>
                    {x.updated_on && x.at_close !== x.tracked && (
                      <span className="t-small">
                        {STATUS[x.at_close ?? ""]} when it ended → {STATUS[x.tracked]} on {formatDate(x.updated_on)}
                      </span>
                    )}
                  </span>
                  {x.can_update === false ? (
                    <span className="t-small rounded-full bg-tint px-3 py-1 font-semibold text-action">Moved to cycle {state.cycle.cycle_number}</span>
                  ) : (
                    <StatusStepper
                      value={x.tracked}
                      readOnly={x.at_close === "done"}
                      label={`Status of: ${x.text}`}
                      onSelect={(progress) => run("update_closed_commitment", { commitment_id: x.commitment_id, progress })}
                    />
                  )}
                </li>
              ))}
              {!promised.length && focus.map((q) => <li key={q} className="py-2"><QPill id={q} /></li>)}
            </ul>
            {feedback}
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4 border-t border-line bg-tint px-8 py-3.5">
          <div>
            <p className="text-[1rem] font-bold leading-snug text-action">Next step</p>
            <p className="text-[1.5rem] font-bold leading-tight">
              {left && cycle.cycle_id === closed[0].cycle_id ? `Finish them here any time, or bring them to cycle ${state.cycle.cycle_number}` : "Choose what to work on next"}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <RemindMe />
            <Link href="/results" className="press inline-flex min-h-12 items-center gap-3 rounded-lg bg-brand px-7 text-[1.25rem] font-bold text-white hover:bg-rise">
              Go to cycle {state.cycle.cycle_number}
              <ArrowIcon />
            </Link>
          </div>
        </div>
      </section>

      <section className="rounded-[10px] border border-line bg-surface px-8 py-4">
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <h2 className="text-[1.0625rem] font-semibold">
            So far: <span className={`text-[1.5rem] font-bold ${kept ? "text-rise" : ""}`}>{kept}</span> of {all} promises kept
          </h2>
          <span className="flex gap-5">
            <TextLink href={`/summary?cycle=${cycle.cycle_id}`}>Summary to share</TextLink>
            <TextLink href="/history">Decision history</TextLink>
          </span>
        </div>
        {/* every cycle as a stop, the one under way dashed, the next survey at the end */}
        <ol className="mt-4 flex gap-0 overflow-x-auto pb-1">
          {path.map((c) => (
            <li key={c.cycle_id} className="relative min-w-36 flex-1 text-center">
              <span aria-hidden className="absolute left-1/2 top-5 h-1 w-full bg-brand" />
              <Link href={`/done?cycle=${c.cycle_id}`} className="group relative z-10 inline-block">
                <span className={`mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-brand text-white ${c.cycle_id === cycle.cycle_id ? "ring-[6px] ring-tint" : ""}`}>
                  <CheckIcon size={18} />
                </span>
                <span className="mt-2 block font-bold group-hover:underline">Cycle {c.cycle_number}</span>
                <span className="block">{doneOf(c)} of {(c.commitments ?? []).length} done</span>
              </Link>
            </li>
          ))}
          <li className="relative min-w-36 flex-1 text-center">
            {state.next_value && <span aria-hidden className="absolute left-1/2 top-5 h-1 w-full bg-line" />}
            <span className="relative z-10 mx-auto flex h-11 w-11 items-center justify-center rounded-full border-4 border-brand bg-surface">
              <span className="h-3 w-3 rounded-full bg-brand" />
            </span>
            <span className="mt-2 block font-bold text-action">Cycle {state.cycle.cycle_number}</span>
            <span className="block">now</span>
          </li>
          {state.next_value && (
            <li className="min-w-36 flex-1 text-center">
              <span className="relative z-10 mx-auto flex h-11 w-11 items-center justify-center rounded-full border-2 border-dashed border-muted bg-surface font-bold text-muted">?</span>
              <span className="mt-2 block font-bold">Next survey</span>
              <span className="block">{state.next_value.replace(/^next value:\s*/i, "").replace(/\s*survey$/i, "")}</span>
            </li>
          )}
        </ol>
      </section>
    </div>
  );
}
