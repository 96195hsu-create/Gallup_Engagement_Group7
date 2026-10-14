"use client";

import Link from "next/link";
import { useState } from "react";
import { api, SCREENS } from "@/lib/api";
import { useTeam } from "@/lib/team";

type Feedback = { text: string; screen?: number | null; kind: "warning" | "status" };

/** Runs a SPEC 5.2 action and shows inline feedback near the control that caused it. */
export function useAction() {
  const { teamId, refresh } = useTeam();
  const [feedback, setFeedback] = useState<Feedback | null>(null);

  async function run(action: string, body: Record<string, unknown> = {}) {
    setFeedback(null);
    try {
      const r = await api.action(teamId, action, body);
      if (r.not_built && r.message) setFeedback({ text: r.message, kind: "status" });
      else if (!r.ok && r.message) setFeedback({ text: r.message, screen: r.go_to_screen, kind: "warning" });
      await refresh();
      return r;
    } catch {
      setFeedback({ text: "Couldn't reach the app server. Check that it's running, then try again.", kind: "warning" });
    }
  }

  const element = feedback && (
    <div
      role="status"
      className={`settle t-small mt-4 flex items-center gap-3 rounded-xl px-4 py-3 ${feedback.kind === "status" ? "bg-fill text-ink" : "bg-mid-bg text-ink"}`}
    >
      <span>{feedback.text}</span>
      {feedback.screen ? (
        <Link href={SCREENS[String(feedback.screen)].href} className="ml-auto font-medium text-action hover:underline">
          Go to {SCREENS[String(feedback.screen)].name}
        </Link>
      ) : null}
    </div>
  );
  return { run, feedback: element };
}
