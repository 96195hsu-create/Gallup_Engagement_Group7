"use client";

import { CycleGoalPath } from "@/components/GoalPath";
import { useEffect, useState } from "react";
import { DateField } from "@/components/DateField";
import { LockedStep, StepBanner, useStep } from "@/components/flow";
import { ShareLink } from "@/components/ShareLink";
import { ActionBar, Button, ButtonLink, Empty, Note, Page, PageHeader, QPill, Tag, TaskCard } from "@/components/ui";
import { BarAnchor, RouteMap } from "@/components/RouteMap";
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

  // the form closes at the meeting: the invitation's date, else the date chosen in step 2
  useEffect(() => {
    const id = requestAnimationFrame(() => setCloses((c) => c || invite?.sent?.meeting_date || readLocal(MEETING_DATE_KEY(teamId))));
    return () => cancelAnimationFrame(id);
  }, [invite, teamId]);

  if (!flow.open) return <LockedStep screen={4} title="Gather input" />;
  const form = input?.form ?? null;
  const questions = input?.questions ?? [];
  const picked = chosen ?? input?.kit_questions ?? [];
  const toggle = (q: string) => setChosen(picked.includes(q) ? picked.filter((x) => x !== q) : [...picked, q]);
  const votes = input?.votes ?? {};
  const maxVote = Math.max(1, ...Object.values(votes));
  const themes = input?.themes?.themes ?? [];
  const inTheme = new Set(themes.flatMap((t) => t.question_indexes));
  // the same question asked by several people shows once, with how many asked it (still no names or order)
  const asked = questions.reduce<Record<string, number>>((n, q) => ({ ...n, [q]: (n[q] ?? 0) + 1 }), {});
  const shownOnce = new Set<string>();
  const once = (items: string[]) => items.filter((q) => q && !shownOnce.has(q) && shownOnce.add(q));
  const groups = themes.length
    ? [
        ...themes.map((t) => ({ title: t.title, items: once(t.question_indexes.map((i) => questions[i])) })),
        { title: "Other questions", items: once(questions.filter((_, i) => !inTheme.has(i))) },
      ]
    : [{ title: "", items: once(questions) }];
  const formUrl = `/form?team=${teamId}&cycle=${state?.cycle.cycle_id ?? ""}`;

  return (
    <Page
      bar={
        flow.readOnly ? undefined : (
          <ActionBar
            next={input?.kit_questions.length ? `${input.kit_questions.length} team questions are in the meeting's question list (order it in step 2)` : "After the meeting, record what was agreed"}
          >
            {input?.shown && (
              <Button busy={pending === "add_form_questions"} busyLabel="Adding…" onClick={() => run("add_form_questions", { questions: picked })}>
                Add chosen questions to the meeting
              </Button>
            )}
            {/* one filled button per screen: until the form is open, "Open the form" is the thing to do */}
            <ButtonLink href="/meeting" variant={form ? "primary" : "dark"} icon="arrow">
              Go to step 5
            </ButtonLink>
          </ActionBar>
        )
      }
    >
      <PageHeader step={4} title="Gather input" pills={<Tag>Optional · anonymous</Tag>}>
        The team picks where to start and sends questions, anonymously. Give it 2–3 days; answers show once 4 people reply.
      </PageHeader>
      <StepBanner screen={4} />
      <CycleGoalPath />
      <RouteMap
        label="Parts of this step"
        finished={flow.readOnly}
        parts={[
          { id: "part-form", icon: "form", title: "Open the form", state: form ? "done" : flow.readOnly ? "todo" : "now" },
          { id: "part-said", icon: "answers", title: "What the team said", state: input?.kit_questions.length ? "done" : input?.shown ? "now" : "todo" },
          { id: "part-next", icon: "next", title: "Add to the kit ↓", state: input?.kit_questions.length ? "done" : input?.shown ? "now" : "todo" },
        ]}
      />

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
            <p>
              <span className="font-semibold">{form.open ? "Open" : "Closed"}</span> · closes {form.closes_at} ·{" "}
              <span className="font-semibold">{form.response_count}</span> answers
            </p>
            <p className="t-small mt-1 text-muted">Reminder to the team on {form.reminder_on}.</p>
            {form.open && !flow.readOnly && (
              <ShareLink
                path={formUrl}
                message={(url) =>
                  `Before our team conversation, please take 2 minutes: pick the topic we should start with and add any question you want to raise. It is anonymous: no names are kept. ${url}`
                }
              />
            )}
            {form.open && !flow.readOnly && (
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <a
                  href={formUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="press inline-flex min-h-10 items-center rounded-lg border border-brand px-4 font-semibold text-action hover:bg-tint"
                >
                  Open the team’s form ↗
                </a>
                {presenter && (
<Button variant="outline" busy={pending === "add_sample_responses"} busyLabel="Adding…" onClick={() => run("add_sample_responses")}>
                  Add 5 sample answers (demo)
                </Button>
)}
              </div>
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
            <h3 className="font-semibold">Where to start</h3>
            <ul className="mt-2 space-y-1.5">
              {input.options.map((o) => (
                <li key={o.item_id} className="flex items-center gap-3">
                  <span className="w-44 shrink-0">
                    <QPill id={o.item_id} size="sm" /> {o.short_name}
                  </span>
                  <span className="h-2.5 rounded-full bg-brand" style={{ width: `${((votes[o.item_id] ?? 0) / maxVote) * 50}%` }} aria-hidden />
                  <span className="t-small font-semibold">{votes[o.item_id] ?? 0}</span>
                </li>
              ))}
            </ul>
            <div className="mt-6 flex flex-wrap items-center gap-3">
              <h3 className="mr-auto font-semibold">Questions ({Object.keys(asked).length}) · tick the ones to bring</h3>
              {!flow.readOnly && (
                <Button variant="outline" busy={pending === "group_form_questions"} busyLabel="Grouping…" onClick={() => run("group_form_questions")}>
                  {themes.length ? "Group again" : "Group into themes"}
                </Button>
              )}
            </div>
            {groups.map((g) =>
              g.items.length ? (
                <div key={g.title || "all"} className="mt-3">
                  {g.title && <p className="t-small font-semibold text-muted">{g.title}</p>}
                  <ul className="mt-1 space-y-1.5">
                    {g.items.map((q) => (
                      <li key={q}>
                        <label className="flex cursor-pointer items-start gap-2.5">
                          <input
                            type="checkbox"
                            checked={picked.includes(q)}
                            disabled={flow.readOnly}
                            onChange={() => toggle(q)}
                            className="mt-1 h-4 min-h-0 w-4 accent-[var(--brand)]"
                          />
                          <span>
                            {q}
                            {asked[q] > 1 && <span className="t-small text-muted"> · asked by {asked[q]} people</span>}
                          </span>
                          {input.kit_questions.includes(q) && <Tag tone="green">In the kit</Tag>}
                        </label>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null,
            )}
            <Note>Shown in random order, without names or times. Themes are an AI draft; they never guess who asked.</Note>
          </>
        )}
      </TaskCard>
      <BarAnchor id="part-next" />
    </Page>
  );
}
