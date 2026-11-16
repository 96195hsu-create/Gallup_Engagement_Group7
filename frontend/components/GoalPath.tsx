"use client";

import { QPill } from "@/components/ui";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

type Item = { item_id: string; role?: string; mean?: string; change?: string | null; short_name?: string };

/** Goal -> Q12 items -> actions in one line (judges' feedback: make the path from the business goal to the team's
 *  actions explicit). Every number is the back end's formatted result; the front end computes nothing. The goal sits
 *  beside the items, never as their cause: the survey does not show that one causes the other. */
export function GoalPath({
  goal,
  items,
  focus,
  actions,
}: {
  goal: string | null | undefined;
  items: Item[];
  focus?: string[];
  actions?: number;
}) {
  const shown = focus?.length ? items.filter((i) => focus.includes(i.item_id)) : items;
  if (!shown.length) return null; // no items yet (or results hidden): nothing to link
  return (
    <nav aria-label="From your goal to the team's actions" className="t-small mt-4 flex flex-wrap items-center gap-x-3 gap-y-1.5 rounded-lg bg-soft px-4 py-2">
      <Step label="Goal">{goal ?? <span className="text-muted">Not set yet</span>}</Step>
      <Arrow />
      <Step label={focus?.length ? "Items to improve" : "Q12 items"}>
        <span className="flex flex-wrap gap-x-3 gap-y-1">
          {shown.map((i) => (
            <span key={i.item_id} className="inline-flex items-center gap-1.5">
              <QPill id={i.item_id} size="sm" />
              {i.mean && (
                <span className="t-small text-muted">
                  {i.mean}
                  {i.change ? ` (${i.change})` : ""}
                </span>
              )}
            </span>
          ))}
        </span>
      </Step>
      <Arrow />
      <Step label="Team actions">
        {actions === undefined ? <span className="text-muted">Agreed in the meeting</span> : actions === 0 ? <span className="text-muted">None yet</span> : `${actions} agreed`}
      </Step>
    </nav>
  );
}

/** A context strip, not boxes: it must not look like the step's own parts (the route map below it). */
function Step({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <span className="inline-flex flex-wrap items-center gap-x-1.5">
      <span className="text-muted">{label}:</span>
      <span className="font-semibold">{children}</span>
    </span>
  );
}

function Arrow() {
  return (
    <span aria-hidden className="self-center text-muted">
      →
    </span>
  );
}

/** The same path for a step that has no results of its own on screen (steps 3, 4 and 6): reads the goal and this
 *  cycle's items from the back end. */
export function CycleGoalPath({ actions }: { actions?: number }) {
  const { state } = useTeam();
  const results = useData(api.results);
  const cards = (state?.cycle.step ?? 0) >= 1 ? (results?.cards ?? []) : [];
  if (!cards.length) return null;
  return <GoalPath goal={state?.goal?.label} items={cards} actions={actions} />;
}
