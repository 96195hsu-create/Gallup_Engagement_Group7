"use client";

import { useEffect, useState } from "react";
import { FLOW, HREF, NAME, currentScreen, isOpen, isReadOnly, type Screen } from "@/lib/flow";
import { useTeam } from "@/lib/team";
import { PREVIEW } from "./previews";
import { ActionBar, Button, ButtonLink, Page, PageHeader, Tag } from "./ui";
import { useAction } from "./useAction";

/** Where this screen stands in the cycle (lib/flow.ts). Before the state loads, a screen counts as open. */
export function useStep(screen: Screen) {
  const { state } = useTeam();
  const stage = state?.cycle.stage ?? 0;
  const reopened = state?.cycle.reopened_from ?? null;
  return {
    stage,
    loaded: Boolean(state),
    open: !state || isOpen(screen, stage),
    readOnly: Boolean(state) && isReadOnly(screen, stage, reopened),
    editing: reopened !== null && currentScreen(stage) === screen,
  };
}

/** A step not reached yet: what it is for and an example of what it holds. It has no controls; the one button leads to
 *  the work that opens it. */
export function LockedStep({ screen, title }: { screen: Screen; title: string }) {
  const { m } = useTeam();
  const { stage } = useStep(screen);
  const rule = FLOW[screen];
  let to = rule.lockedGoTo; // the first step that can be worked on now, never another preview
  while (!isOpen(to, stage)) to = FLOW[to].lockedGoTo;
  return (
    <Page
      bar={
        <ActionBar label="Preview" next={rule.locked}>
          <ButtonLink href={HREF[to]} variant="primary" icon="arrow">
            Go to step {to}: {NAME[to]}
          </ButtonLink>
        </ActionBar>
      }
    >
      <PageHeader step={screen} title={title} pills={<Tag>Preview</Tag>}>
        {rule.does}
      </PageHeader>
      <p role="status" className="t-small rounded-lg border border-line bg-soft px-4 py-3">
        <span className="font-semibold">Preview · </span>
        {m("PREVIEW_NOTE")}
      </p>
      <div inert className="space-y-6">
        {PREVIEW[screen]}
      </div>
    </Page>
  );
}

/** What a page says about its place in the flow: read-only with its Edit button, being edited with Cancel, or
 *  overtaken by an earlier change. `onEdit` replaces the Edit action on a step that is changed in place (the kit). */
export function StepBanner({ screen, onEdit }: { screen: Screen; onEdit?: () => void }) {
  const { state, m } = useTeam();
  const flow = useStep(screen);
  const { run, feedback, pending } = useAction();
  const [asking, setAsking] = useState(false);
  const edit = FLOW[screen].edit;
  const stale = state?.stale.filter((s) => s.screen === screen) ?? [];
  const startEdit = async () => {
    if (!edit?.action) return;
    if ((await run(edit.action))?.ok) setAsking(false);
  };
  return (
    <>
      {flow.editing && (
        <div role="status" className="t-small flex flex-wrap items-center gap-3 rounded-lg border-2 border-brand bg-tint/40 px-4 py-3">
          <p className="min-w-0 flex-1">
            <span className="font-semibold">Editing · </span>
            {m(screen === 5 ? "EDITING_MEETING" : "EDITING_REVIEW")}
          </p>
          <Button variant="outline" busy={pending === "cancel_edit"} busyLabel="Cancelling…" onClick={() => run("cancel_edit")}>
            Cancel, keep it as it was
          </Button>
        </div>
      )}
      {flow.readOnly && (
        <div role="status" className="t-small flex flex-wrap items-center gap-3 rounded-lg border border-line bg-soft px-4 py-3">
          <p className="min-w-0 flex-1">
            <span className="font-semibold">Read-only · </span>
            {FLOW[screen].readOnly}
          </p>
          {edit && !asking && (
            <Button variant="outline" onClick={() => (onEdit ? onEdit() : setAsking(true))}>
              {edit.label}
            </Button>
          )}
        </div>
      )}
      {flow.readOnly && asking && edit?.confirm && (
        <div className="settle rounded-lg border border-line bg-surface p-4" role="group" aria-label={edit.label}>
          <p>{m(edit.confirm)}</p>
          <div className="mt-3 flex flex-wrap gap-3">
            <Button variant="primary" busy={pending === edit.action} busyLabel="Opening…" onClick={startEdit}>
              Yes, {edit.label.toLowerCase()}
            </Button>
            <Button variant="outline" onClick={() => setAsking(false)}>
              Keep it as it is
            </Button>
          </div>
        </div>
      )}
      {stale.map((s) => (
        <p key={s.text} role="status" className="t-small rounded-lg bg-fall-bg px-4 py-3 text-ink">
          {s.text}
        </p>
      ))}
      {feedback}
    </>
  );
}

/** Pages with editable drafts report unsaved edits, so leaving or switching team asks first. */
export function useUnsaved(dirty: boolean) {
  const { setUnsaved } = useTeam();
  useEffect(() => {
    setUnsaved(dirty);
    return () => setUnsaved(false);
  }, [dirty, setUnsaved]);
}
