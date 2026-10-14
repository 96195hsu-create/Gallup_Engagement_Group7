"use client";

import { useState } from "react";
import { Button, Empty, PageTitle, Panel } from "@/components/ui";
import { useAction } from "@/components/useAction";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";
import { useData } from "@/lib/useData";

/** Screen 2: Conversation kit. The kit asks questions; it never offers possible causes. */
export default function KitPage() {
  const { m } = useTeam();
  const results = useData(api.results);
  const { run, feedback, pending } = useAction();
  const cards = results?.cards ?? [];
  const [focus, setFocus] = useState<string[] | null>(null);
  const selected = focus ?? cards.map((c) => c.item_id);
  const [minutes, setMinutes] = useState(30);

  const toggle = (id: string) => setFocus(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id]);
  const managerDriven = cards.filter((c) => selected.includes(c.item_id) && c.manager_driven);

  return (
    <div className="mx-auto max-w-[1080px]">
      <PageTitle title="Conversation kit" subtitle="Bring questions, not answers. The reasons come from your team." />

      <Panel>
        <h2 className="t-headline">What the conversation is about</h2>
        <p className="t-small mt-0.5 text-muted">Pick one to three items. The three picks from your results are selected.</p>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          {cards.length === 0 && <span className="t-small text-muted">Set a business goal on Results to see this cycle&apos;s picks.</span>}
          {cards.map((c) => {
            const on = selected.includes(c.item_id);
            return (
              <button
                key={c.item_id}
                onClick={() => toggle(c.item_id)}
                aria-pressed={on}
                className={`press t-small rounded-full px-3.5 py-1.5 ${on ? "bg-action text-white" : "bg-fill text-ink hover:bg-black/[0.1]"}`}
              >
                <span className="font-medium">{c.item_id}</span> {c.label}
              </button>
            );
          })}
          <select value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} className="t-small ml-auto px-3 py-1.5" aria-label="Meeting length">
            {[20, 30, 45].map((mins) => (
              <option key={mins} value={mins}>
                {mins} minutes
              </option>
            ))}
          </select>
          <Button busy={pending === "generate_kit"} primary onClick={() => run("generate_kit", { focus_items: selected, minutes })}>
            Generate conversation kit
          </Button>
        </div>
        {feedback}
      </Panel>

      <div className="mt-6">
        {/* SPEC 6.3 EMPTY_SCREEN_2, word for word */}
        <Empty title={m("EMPTY_SCREEN_2")}>
          {managerDriven.length
            ? `${managerDriven.map((c) => c.item_id).join(" and ")} depend most on you, so the kit will start with questions for you to think about first.`
            : undefined}
        </Empty>
      </div>

      <div className="mt-6 flex justify-end gap-3">
        <Button busy={pending === "save_kit_edits"} onClick={() => run("save_kit_edits")}>Save kit edits</Button>
        <Button onClick={() => window.print()}>Print kit</Button>
      </div>
    </div>
  );
}
