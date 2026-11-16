"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useTeam } from "@/lib/team";

type Kind = "chat" | "cards" | "kit" | "meeting_draft" | "review_draft";

/** Good, Fine or Bad on AI output (backend core/feedback.py). It changes nothing on the page or in the record; the
 *  ratings become evaluation items (Bad) and prompt examples (Good). */
const RATINGS: [1 | 0 | -1, string][] = [
  [1, "Good"],
  [0, "Fine"],
  [-1, "Bad"],
];

export function Feedback({
  kind,
  refId,
  className = "",
  onBad,
  badLabel = "Write it again",
  onUndo,
}: {
  kind: Kind;
  refId?: number;
  className?: string;
  /** offered right after Bad (UX review item 22): the page's own regenerate action */
  onBad?: () => unknown;
  badLabel?: string;
  /** after the redo: back to the version before it (restore_draft, nothing is deleted) */
  onUndo?: () => unknown;
}) {
  const { teamId } = useTeam();
  const [rated, setRated] = useState<1 | 0 | -1 | null>(null);
  const [message, setMessage] = useState("");
  const [redone, setRedone] = useState(false);

  const send = async (rating: 1 | 0 | -1) => {
    try {
      const r = await api.feedback(teamId, { kind, rating, ...(refId ? { ref_id: refId } : {}) });
      setRated(r.ok ? rating : null);
      setMessage(r.message ?? "");
    } catch {
      setMessage("");
    }
  };

  return (
    <span className={`t-caption inline-flex flex-wrap items-center gap-1 ${className}`} role="group" aria-label="Rate this AI output">
      {rated === null ? (
        <>
          <span className="mr-0.5 text-muted">Rate this:</span>
          {RATINGS.map(([rating, label]) => (
            <button
              key={label}
              type="button"
              onClick={() => send(rating)}
              className="press min-h-8 cursor-pointer rounded-full border border-line px-3 text-muted hover:border-muted hover:text-ink"
            >
              {label}
            </button>
          ))}
          {message && (
            <span className="text-muted" role="status">
              {message}
            </span>
          )}
        </>
      ) : (
        <span className="text-muted" role="status">
          {RATINGS.find(([r]) => r === rated)?.[1]} · {message}
          {rated === -1 && onBad && !redone && (
            <button
              type="button"
              onClick={async () => {
                await onBad();
                setRedone(true);
              }}
              className="press ml-2 cursor-pointer rounded-full border border-brand min-h-8 px-3 font-semibold text-action"
            >
              {badLabel}
            </button>
          )}
          {redone && onUndo && (
            <button
              type="button"
              onClick={async () => {
                await onUndo();
                setRedone(false);
              }}
              className="press ml-2 cursor-pointer rounded-full border border-line min-h-8 px-3 font-semibold text-ink hover:border-muted"
            >
              Undo: previous version
            </button>
          )}
        </span>
      )}
    </span>
  );
}
