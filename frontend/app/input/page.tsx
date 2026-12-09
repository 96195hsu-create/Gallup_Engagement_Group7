"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { DateField } from "@/components/DateField";
import { LockedStep, StepBanner, useStep } from "@/components/flow";
import { ShareLink } from "@/components/ShareLink";
import { ActionBar, Button, ButtonLink, Empty, Page, PageHeader, Tag, TaskCard } from "@/components/ui";
import { BarAnchor } from "@/components/RouteMap";
import { useAction } from "@/components/useAction";
import { api } from "@/lib/api";
import { MEETING_DATE_KEY, readLocal } from "@/lib/local";
import { usePresenter } from "@/lib/presenter";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";
import { tomorrow } from "@/lib/format";

/** Step 4 of 7, optional (SPEC 15.2): an anonymous pre-meeting form. Nothing shows below FORM_MIN_N answers; chosen
 *  questions go to the kit as "Questions from the team". */
export default function InputPage() {
  const { teamId, state } = useTeam();
  const presenter = usePresenter();
  const flow = useStep(4);
  const input = useData(api.input);
  const invite = useData(api.invite);
  const { run, feedback, pending } = useAction();
  const [closes, setCloses] = useState("");
  const [chosen, setChosen] = useState<string[] | null>(null);
  const [sharing, setSharing] = useState(false); // "Share again" in the one-line form card
  const [startTopic, setStartTopic] = useState<string | null>(null); // the topic to start with; the team's pick by default
  const router = useRouter();

  // the form closes at the meeting: the invitation's date, else the date chosen in step 2
  useEffect(() => {
    const id = requestAnimationFrame(() => setCloses((c) => c || invite?.sent?.meeting_date || readLocal(MEETING_DATE_KEY(teamId))));
    return () => cancelAnimationFrame(id);
  }, [invite, teamId]);

  if (!flow.open) return <LockedStep screen={4} title="Gather input" />;
  const form = input?.form ?? null;
  const questions = input?.questions ?? [];
  const saved = input?.kit_questions ?? [];
  // the same question asked by several people shows once, with how many asked it (still no names or order)
  const asked = questions.reduce<Record<string, number>>((n, q) => ({ ...n, [q]: (n[q] ?? 0) + 1 }), {});
  // smart default (user request 2026-11-17): nothing in the meeting yet, so the two questions most people asked start
  // selected; the manager keeps them or changes them, then confirms once in the bar
  const top2 = Object.keys(asked).sort((a, b) => asked[b] - asked[a]).slice(0, 2);
  const picked = chosen ?? (saved.length ? saved : top2);
  const toggle = (q: string) => setChosen(picked.includes(q) ? picked.filter((x) => x !== q) : [...picked, q]);
  const votes = input?.votes ?? {};
  const maxVote = Math.max(1, ...Object.values(votes));
  // the vote's result in words, only when one topic clearly leads (a tie names nobody)
  const leaders = (input?.options ?? []).filter((o) => (votes[o.item_id] ?? 0) === maxVote && maxVote > 0 && (votes[o.item_id] ?? 0) > 0);
  const topVote = leaders.length === 1 ? leaders[0] : null;
  const start = startTopic ?? topVote?.item_id ?? input?.options?.[0]?.item_id ?? null;
  // one confirm for the whole part: the selected questions into the meeting, the chosen topic first, back to Plan the meeting
  const confirm = async () => {
    const added = await run("add_form_questions", { questions: picked });
    if (!added?.ok) return;
    if (start && !(await run("set_start_topic", { item_id: start }))?.ok) return;
    router.push("/kit?part=3");
  };
  // only groups that are one of the meeting's topics count; an older grouping without topics shows as one plain list
  const topicIds = new Set((input?.options ?? []).map((o) => o.item_id));
  const themes = (input?.themes?.themes ?? []).filter((t) => t.item_id && topicIds.has(t.item_id));
  const inTheme = new Set(themes.flatMap((t) => t.question_indexes));
  const shownOnce = new Set<string>();
  const once = (items: string[]) => items.filter((q) => q && !shownOnce.has(q) && shownOnce.add(q));
  const groups = themes.length
    ? [
        // the voted topics, most votes first; everything else under "Other questions" (user request 2026-11-17)
        ...[...themes]
          .sort((a, b) => (votes[b.item_id!] ?? 0) - (votes[a.item_id!] ?? 0))
          .map((t) => ({ title: t.title, item_id: t.item_id ?? null, items: once(t.question_indexes.map((i) => questions[i])) })),
        { title: "Other questions", item_id: null, items: once(questions.filter((_, i) => !inTheme.has(i))) },
      ]
    : [{ title: "", item_id: null, items: once(questions) }];
  const formUrl = `/form?team=${teamId}&cycle=${state?.cycle.cycle_id ?? ""}`;

  return (
    <Page
      bar={
        // always a way back to "Get ready" in step 2, where steps 3 and 4 start (user request 2026-11-17)
        flow.readOnly ? (
          <ActionBar next="Invite and Gather input start from Get ready in Plan the meeting">
            <ButtonLink href="/kit?part=3" variant="dark">
              Back to Plan the meeting
            </ButtonLink>
          </ActionBar>
        ) : (
          <ActionBar next={input?.shown ? "You can come back and change this later" : "Back to Get ready when you are done"}>
            {/* steps 3 and 4 branch off "Get ready" in step 2, so finishing goes back there, never on to step 5 (user
                request 2026-11-17). Once the answers show, one confirm adds the questions and the start topic */}
            {input?.shown ? (
              <Button variant="primary" icon="arrow" busy={pending === "add_form_questions" || pending === "set_start_topic"} busyLabel="Adding…" onClick={confirm}>
                {picked.length ? `Add to the meeting (${picked.length})` : "Done, back to Plan the meeting"}
              </Button>
            ) : (
              <ButtonLink href="/kit?part=3" variant={form ? "primary" : "dark"} icon="arrow">
                {form ? "Done, back to Plan the meeting" : "Back to Plan the meeting"}
              </ButtonLink>
            )}
          </ActionBar>
        )
      }
    >
      <PageHeader step={4} title="Gather input" />
      <StepBanner screen={4} />

      <TaskCard n={1} id="part-form" title="Open the team’s form" status={form ? "done" : flow.readOnly ? "todo" : "now"}>
        {!form ? (
          flow.readOnly ? (
            <p className="text-muted">No form was opened for this cycle.</p>
          ) : (
            <div className="flex flex-wrap items-end gap-4">
              <label className="flex flex-col gap-1">
                <span className="t-small text-muted">Closes at the meeting on</span>
                <DateField label="Form closes" value={closes} min={tomorrow(state?.demo_today)} onChange={setCloses} className="min-h-11" />
              </label>
              <Button variant="primary" busy={pending === "open_form"} busyLabel="Opening…" onClick={() => run("open_form", { closes_at: closes })}>
                Open the form
              </Button>
            </div>
          )
        ) : (
          <>
            {input?.shown ? (
              <>
            {/* once the answers show below, this card is one line; sharing again opens on a click (user request) */}
            <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
              <span className="font-semibold tabular-nums">{form.response_count}</span>
              <span>{form.response_count === 1 ? "answer" : "answers"}</span>
              <span className="t-small text-muted">
                {form.open ? "Open" : "Closed"} · closes {form.closes_at}
              </span>
              {form.open && (
                <a href={formUrl} target="_blank" rel="noreferrer" className="t-small ml-auto font-semibold text-action hover:underline">
                  See the form as the team sees it ↗
                </a>
              )}
              {form.open && !flow.readOnly && (
                <button type="button" onClick={() => setSharing(!sharing)} aria-expanded={sharing} className="t-small cursor-pointer font-semibold text-action hover:underline">
                  {sharing ? "Hide" : "Share again"}
                </button>
              )}
            </p>
                {sharing && (
                  <>
            {form.open && !flow.readOnly && (
              <ShareLink
                path={formUrl}
                subject="Before our team conversation: 2 minutes, anonymous"
                message={(url) =>
                  `Before our team conversation, please take 2 minutes: pick the topic we should start with and add any question you want to raise. It is anonymous: no names are kept. ${url}`
                }
              />
            )}
            {form.open && !flow.readOnly && (
              <p className="t-small mt-4 flex flex-wrap items-center gap-x-5 gap-y-2">
                <a href={formUrl} target="_blank" rel="noreferrer" className="font-semibold text-action hover:underline">
                  See the form as the team sees it ↗
                </a>
                {presenter && (
                  <button
                    type="button"
                    disabled={pending === "add_sample_responses"}
                    onClick={() => run("add_sample_responses")}
                    className="cursor-pointer text-muted underline decoration-dotted hover:text-ink disabled:cursor-wait"
                  >
                    {pending === "add_sample_responses" ? "Adding…" : "Demo: add 5 sample answers"}
                  </button>
                )}
              </p>
            )}
                  </>
                )}
              </>
            ) : (
              <>
            {/* the number that matters first, large; when and how long, small after it */}
            <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
              <span className="text-[1.75rem] font-semibold leading-none tabular-nums">{form.response_count}</span>
              <span className="text-[1.0625rem]">{form.response_count === 1 ? "answer" : "answers"} so far</span>
              <span className="t-small text-muted">
                {form.open ? "Open" : "Closed"} · closes {form.closes_at} · reminder on {form.reminder_on}
              </span>
            </p>
            {form.open && !flow.readOnly && (
              <ShareLink
                path={formUrl}
                subject="Before our team conversation: 2 minutes, anonymous"
                message={(url) =>
                  `Before our team conversation, please take 2 minutes: pick the topic we should start with and add any question you want to raise. It is anonymous: no names are kept. ${url}`
                }
              />
            )}
            {form.open && !flow.readOnly && (
              <p className="t-small mt-4 flex flex-wrap items-center gap-x-5 gap-y-2">
                <a href={formUrl} target="_blank" rel="noreferrer" className="font-semibold text-action hover:underline">
                  See the form as the team sees it ↗
                </a>
                {presenter && (
                  <button
                    type="button"
                    disabled={pending === "add_sample_responses"}
                    onClick={() => run("add_sample_responses")}
                    className="cursor-pointer text-muted underline decoration-dotted hover:text-ink disabled:cursor-wait"
                  >
                    {pending === "add_sample_responses" ? "Adding…" : "Demo: add 5 sample answers"}
                  </button>
                )}
              </p>
            )}
              </>
            )}
          </>
        )}
        {feedback}
      </TaskCard>

      <TaskCard
        n={2}
        id="part-said"
        title="What the team said"
        status={input?.shown && !flow.readOnly ? "now" : "todo"}
        aside={input?.themes?.source === "model" ? <span className="t-small text-muted">Grouped by AI</span> : undefined}
      >
        {!form ? (
          <Empty title="No form yet." />
        ) : !input?.shown ? (
          <Empty title={input?.hidden_message ?? ""}>
            {form.response_count} of {input?.min_n} answers so far.
          </Empty>
        ) : (
          <>
            {/* two parts, each under a heavy-ruled heading (as the questions under their item in step 2) */}
            {/* the form asks two separate things: a vote on which topic to start with, and open questions. Each part says
                which one it shows, and the vote says its result in words */}
            <h3 className="border-b-2 border-ink pb-1.5 text-[1.0625rem] font-semibold">Which topic to start with</h3>
            {/* radio cards: the vote stays visible (bar and count), and a click changes where the meeting starts */}
            <div role="radiogroup" aria-label="Which topic to start with" className="mt-3 space-y-2">
              {input.options.map((o) => {
                const on = start === o.item_id;
                const n = votes[o.item_id] ?? 0;
                return (
                  <label
                    key={o.item_id}
                    className={`flex cursor-pointer items-center gap-3 rounded-lg border px-3 py-2.5 has-[input:focus-visible]:ring-2 has-[input:focus-visible]:ring-brand ${on ? "border-brand bg-tint" : "border-line bg-surface hover:bg-soft"}`}
                  >
                    <input
                      type="radio"
                      name="start-topic"
                      checked={on}
                      disabled={flow.readOnly}
                      onChange={() => setStartTopic(o.item_id)}
                      className="size-4 shrink-0 accent-[var(--brand)] outline-none"
                    />
                    <span className={`w-44 shrink-0 ${on ? "font-semibold" : ""}`}>{o.short_name}</span>
                    <span className={`h-2.5 rounded-full ${on ? "bg-brand" : "bg-ink/25"}`} style={{ width: `${(n / maxVote) * 40}%` }} aria-hidden />
                    <span className={`t-small tabular-nums ${on ? "font-semibold" : "text-muted"}`}>
                      {n} {n === 1 ? "vote" : "votes"}
                    </span>
                    {topVote?.item_id === o.item_id && (
                      <span className="t-caption ml-auto shrink-0 rounded-full border border-brand bg-surface px-2 py-0.5 font-semibold text-action">★ Team’s pick</span>
                    )}
                  </label>
                );
              })}
            </div>
            <div className="mt-10 flex flex-wrap items-end gap-3 border-b-2 border-ink pb-1.5">
              <h3 className="mr-auto text-[1.0625rem] font-semibold">
                Questions the team wants to raise ({Object.keys(asked).length})
              </h3>
              {/* a reading aid, not an action on the meeting: a quiet link */}
              {!flow.readOnly && (
                <button
                  type="button"
                  disabled={pending === "group_form_questions"}
                  onClick={() => run("group_form_questions")}
                  className="t-small cursor-pointer font-semibold text-action hover:underline disabled:cursor-wait"
                >
                  {pending === "group_form_questions" ? "Grouping…" : (input?.themes?.themes ?? []).length ? "Group again (AI)" : "Group by topic (AI)"}
                </button>
              )}
            </div>
            {groups.map((g) =>
              g.items.length ? (
                <div key={g.title || "all"} className="mt-6">
                  {/* a voted topic shows its name and votes, as in the vote above, so the two read together */}
                  {g.item_id ? (
                    <p className="flex items-center gap-2 border-b border-line pb-2">
                      <span className="text-[1.0625rem] font-semibold">{g.title}</span>
                      <span className="t-small text-muted">· {votes[g.item_id] ?? 0} {(votes[g.item_id] ?? 0) === 1 ? "vote" : "votes"}</span>
                    </p>
                  ) : (
                    g.title && <p className="border-b border-line pb-2 text-[1.0625rem] font-semibold text-muted">{g.title}</p>
                  )}
                  <ul className="mt-2 space-y-2">
                    {/* asked by more than one person first, with a pill saying how many */}
                    {[...g.items].sort((a, b) => (asked[b] ?? 1) - (asked[a] ?? 1)).map((q) => (
                      <li key={q}>
                        <label className={`flex cursor-pointer items-center gap-3 rounded-lg border px-4 py-3 has-[input:focus-visible]:ring-2 has-[input:focus-visible]:ring-brand ${picked.includes(q) ? "border-brand bg-tint" : "border-line bg-surface hover:bg-soft"}`}>
                          <input
                            type="checkbox"
                            checked={picked.includes(q)}
                            disabled={flow.readOnly}
                            onChange={() => toggle(q)}
                            className="size-5 shrink-0 accent-[var(--brand)] outline-none"
                          />
                          <span className="flex-1 text-[1.0625rem]">{q}</span>
                          {asked[q] > 1 && (
                            <span className="t-small inline-flex shrink-0 items-center gap-1.5 rounded-full border border-ink/50 bg-surface px-2.5 py-0.5 font-semibold">
                              <svg width="14" height="14" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden>
                                <circle cx="7" cy="7" r="2.6" /><circle cx="14" cy="7.5" r="2.2" /><path d="M2.5 16c.6-2.6 2.4-4 4.5-4s3.9 1.4 4.5 4M12 12.2c2.3-.4 4.4.9 5 3.8" />
                              </svg>
                              {asked[q]} people asked
                            </span>
                          )}
                          {input.kit_questions.includes(q) && <Tag tone="green">In the meeting</Tag>}
                        </label>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null,
            )}
          </>
        )}
      </TaskCard>
      <BarAnchor id="part-next" />
    </Page>
  );
}
