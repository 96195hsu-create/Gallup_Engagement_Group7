"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { api, errorText, SCREENS } from "@/lib/api";
import { useTeam } from "@/lib/team";

type Feedback = { text: string; screen?: number | null; kind: "warning" | "status" };

/** Runs a SPEC 5.2 action and shows inline feedback near the control that caused it. */
export function useAction() {
  const { teamId, refresh } = useTeam();
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [pending, setPending] = useState<string | null>(null);
  const path = usePathname();

  async function run(action: string, body: Record<string, unknown> = {}) {
    if (pending) return; // one action at a time: a second click while waiting does nothing
    setPending(action);
    setFeedback(null);
    try {
      const r = await api.action(teamId, action, body);
      if (r.ok && r.message) setFeedback({ text: r.message, kind: "status" });
      else if (r.not_built && r.message) setFeedback({ text: r.message, kind: "status" });
      else if (!r.ok && r.message) setFeedback({ text: r.message, screen: r.go_to_screen, kind: "warning" });
      await refresh();
      return r;
    } catch (e) {
      setFeedback({ text: errorText(e), kind: "warning" });
    } finally {
      setPending(null);
    }
  }

  const element = feedback && (
    <div
      role="status"
      className={`settle t-small mt-4 flex items-center gap-3 rounded-lg px-4 py-3 ${feedback.kind === "status" ? "bg-soft text-ink" : "bg-fall-bg text-ink"}`}
    >
      <span>{feedback.text}</span>
      {feedback.screen && SCREENS[String(feedback.screen)].href !== path ? (
        <Link href={SCREENS[String(feedback.screen)].href} className="ml-auto font-semibold text-action underline">
          Go to {SCREENS[String(feedback.screen)].name}
        </Link>
      ) : null}
    </div>
  );
  return { run, feedback: element, pending };
}
