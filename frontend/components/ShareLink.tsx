"use client";

import { useState, useSyncExternalStore } from "react";

/** A link team members open on their own phone or laptop, with a message ready to paste into Teams, Slack or email
 *  (UX review item 24). Nothing is sent from the app; the manager pastes it where the team already talks. */
export function ShareLink({ path, message, subject }: { path: string; message: (url: string) => string; subject: string }) {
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
  // the link first, in a field of its own (it is what the team opens); then two ways to send it: paste a ready
  // message in Teams or Slack, or open a drafted email in the manager's own email app (nothing is sent from here)
  const btn = "press inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-lg border border-action bg-surface px-4 font-semibold text-action hover:bg-tint";
  return (
    <div className="mt-5 rounded-lg border border-line bg-soft p-5">
      <p className="t-panel">Send to the team</p>
      <div className="mt-3 flex items-center gap-2 rounded-lg border border-line bg-surface py-1.5 pl-3 pr-1.5">
        <span className="min-w-0 flex-1 truncate font-mono text-[0.9375rem]" title={url}>
          {url}
        </span>
        <button type="button" onClick={() => copy("link")} className="t-small shrink-0 cursor-pointer rounded-md px-3 py-1.5 font-semibold text-action hover:bg-tint">
          {copied === "link" ? "Copied ✓" : "Copy link"}
        </button>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" onClick={() => copy("message")} className={btn}>
          {copied === "message" ? "Copied ✓ Paste it in Teams or Slack" : "Copy message for Teams or Slack"}
        </button>
        <a href={`mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(message(url))}`} className={btn}>
          Draft an email
        </a>
      </div>
    </div>
  );
}
