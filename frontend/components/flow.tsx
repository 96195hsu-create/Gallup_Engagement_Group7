"use client";

import { useEffect } from "react";
import { FLOW, HREF, NAME, isOpen, isReadOnly, type Screen } from "@/lib/flow";
import { useTeam } from "@/lib/team";
import { ButtonLink, Card, Page, PageHeader } from "./ui";

/** Where this screen stands in the cycle (lib/flow.ts). Before the state loads, a screen counts as open. */
export function useStep(screen: Screen) {
  const { state } = useTeam();
  const step = state?.cycle.step ?? 0;
  return { step, loaded: Boolean(state), open: !state || isOpen(screen, step), readOnly: Boolean(state) && isReadOnly(screen, step), rule: FLOW[screen] };
}

/** Shown instead of a step whose earlier work is not done yet, with one button to where the work is. */
export function LockedStep({ screen, title }: { screen: Screen; title: string }) {
  const to = FLOW[screen].lockedGoTo;
  return (
    <Page>
      <PageHeader step={screen} title={title} />
      <Card className="p-6">
        <p className="t-small font-semibold text-muted">Not open yet</p>
        <p className="mt-1 text-[1.0625rem]">{FLOW[screen].locked}</p>
        <div className="mt-4">
          <ButtonLink href={HREF[to]} variant="primary" icon="arrow">
            Go to step {to}: {NAME[to]}
          </ButtonLink>
        </div>
      </Card>
    </Page>
  );
}

/** The banner on a step that is finished: what was decided stays visible, nothing can be changed. */
export function ReadOnlyBanner({ screen }: { screen: Screen }) {
  return (
    <p role="status" className="t-small rounded-lg border border-line bg-soft px-4 py-3">
      <span className="font-semibold">Read-only · </span>
      {FLOW[screen].readOnly}
    </p>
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
