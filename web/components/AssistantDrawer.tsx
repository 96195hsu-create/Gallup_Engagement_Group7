"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, SCREENS } from "@/lib/api";
import { useTeam } from "@/lib/team";

const SCREEN_OF_PATH: Record<string, string> = {
  "/": "dashboard", "/overview": "dashboard", "/results": "1", "/kit": "2", "/meeting": "3", "/track": "4", "/review": "4", "/scores": "scores", "/history": "history",
};
const SUGGESTIONS = ["Tell me about Q02", "Why did Q02 drop?", "Open the conversation kit"];

/** "Ask the assistant": a drawer opened from the top bar, no scrim, so the page stays usable (ui_reference rule 4). */
export function AssistantDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { teamId, refresh, m } = useTeam();
  const path = usePathname();
  const router = useRouter();
  const [turns, setTurns] = useState<{ role: "user" | "assistant"; text: string; button?: string | null }[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.chatHistory(teamId).then(setTurns).catch(() => setTurns([]));
  }, [teamId]);
  useEffect(() => {
    // scrollIntoView returns a Promise in recent browsers; an effect must not return it.
    void end.current?.scrollIntoView({ block: "end" });
  }, [turns, busy, open]);
  useEffect(() => {
    if (!open) return;
    input.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  async function send(message: string) {
    message = message.trim();
    if (!message || busy) return;
    setTurns((t) => [...t, { role: "user", text: message }]);
    setText("");
    setBusy(true);
    try {
      const r = await api.chat(teamId, message, SCREEN_OF_PATH[path] ?? "1");
      // SPEC 6.1/6.3: MISSING_PREREQ and WHY_REDIRECT show a "Go to {screen}" button; only `navigate` moves.
      setTurns((t) => [...t, { role: "assistant", text: r.reply, button: r.button }]);
      if (r.navigate && SCREENS[r.navigate]) router.push(SCREENS[r.navigate].href);
      await refresh();
    } catch {
      setTurns((t) => [...t, { role: "assistant", text: m("MODEL_UNAVAILABLE") }]);
    } finally {
      setBusy(false);
    }
  }

  if (!open) return null;
  return (
    <aside
      role="dialog"
      aria-label="Ask the assistant"
      className="settle fixed inset-y-0 right-0 z-40 flex w-full max-w-[380px] flex-col border-l border-line bg-surface"
    >
      <div className="flex items-start gap-3 border-b border-line px-5 py-4">
        <div>
          <h2 className="t-panel">Ask the assistant</h2>
          <p className="t-caption text-muted">About this team only. It won&rsquo;t guess why scores changed.</p>
        </div>
        <button type="button" onClick={onClose} aria-label="Close the assistant" className="ml-auto cursor-pointer rounded-lg p-2 hover:bg-page">
          <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden>
            <path d="M3 3l8 8M11 3l-8 8" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
          </svg>
        </button>
      </div>

      <div className="flex-1 space-y-2 overflow-y-auto px-4 py-4 text-[0.875rem]" aria-live="polite">
        {turns.length === 0 && (
          <div className="space-y-2">
            {SUGGESTIONS.map((q) => (
              <button key={q} type="button" onClick={() => send(q)} className="t-small block w-full cursor-pointer rounded-lg border border-line px-3 py-2.5 text-left hover:bg-page">
                {q}
              </button>
            ))}
          </div>
        )}
        {turns.map((t, i) => (
          <div key={i} className={`flex ${t.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[88%] whitespace-pre-wrap rounded-xl px-3.5 py-2 ${t.role === "user" ? "bg-action text-white" : "bg-page"}`}>
              {t.text}
              {t.button && SCREENS[t.button] && (
                <Link href={SCREENS[t.button].href} onClick={onClose} className="t-small mt-2 block font-semibold text-action underline">
                  Go to {SCREENS[t.button].name}
                </Link>
              )}
            </div>
          </div>
        ))}
        {busy && (
          <div className="flex" role="status" aria-label="The assistant is writing…">
            <div className="flex gap-1 rounded-xl bg-page px-4 py-3">
              {[0, 1, 2].map((d) => (
                <span key={d} className="h-1.5 w-1.5 rounded-full bg-muted" style={{ animation: `pulse-dot 1.2s ${d * 0.15}s infinite` }} />
              ))}
            </div>
          </div>
        )}
        <div ref={end} />
      </div>

      <form onSubmit={(e) => { e.preventDefault(); send(text); }} className="flex gap-2 border-t border-line p-3">
        <input ref={input} value={text} onChange={(e) => setText(e.target.value)} placeholder="Ask about your team’s results…" aria-label="Message" className="flex-1 px-3" />
        <button type="submit" className="press min-h-10 cursor-pointer rounded-lg bg-action px-4 font-semibold text-white hover:bg-action-hover">
          Send
        </button>
      </form>
    </aside>
  );
}
