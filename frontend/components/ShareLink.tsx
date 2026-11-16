"use client";

import { useState, useSyncExternalStore } from "react";
import { Button } from "@/components/ui";

/** A link team members open on their own phone or laptop, with a message ready to paste into Teams, Slack or email
 *  (UX review item 24). Nothing is sent from the app; the manager pastes it where the team already talks. */
export function ShareLink({ path, message }: { path: string; message: (url: string) => string }) {
  const origin = useSyncExternalStore(
    () => () => {},
    () => window.location.origin,
    () => "",
  );
  const [copied, setCopied] = useState<"" | "link" | "message">("");
  const url = `${origin}${path}`;
  const copy = async (what: "link" | "message") => {
    try {
      await navigator.clipboard.writeText(what === "link" ? url : message(url));
      setCopied(what);
    } catch {
      setCopied("");
    }
  };
  return (
    <div className="mt-4 rounded-lg border border-line bg-soft p-3">
      <p className="t-caption font-semibold uppercase tracking-wide text-muted">Send to the team</p>
      <p className="mt-1 break-all font-mono text-[0.875rem]">{url}</p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Button variant="outline" onClick={() => copy("message")}>
          {copied === "message" ? "Copied ✓" : "Copy message for Teams or Slack"}
        </Button>
        <Button variant="outline" onClick={() => copy("link")}>
          {copied === "link" ? "Copied ✓" : "Copy link"}
        </Button>
      </div>
    </div>
  );
}
