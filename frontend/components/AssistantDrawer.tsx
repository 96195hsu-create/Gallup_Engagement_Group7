"use client";

import { Feedback } from "@/components/Feedback";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, SCREENS, type ChatSource, type ChatTable } from "@/lib/api";
import { useTeam } from "@/lib/team";

const SCREEN_OF_PATH: Record<string, string> = {
  "/": "dashboard", "/overview": "overview", "/results": "1", "/kit": "2", "/meeting": "3", "/track": "track", "/review": "4", "/scores": "scores", "/history": "history",
};
const SUGGESTIONS = ["Tell me about Q02", "Why did Q02 drop?", "Open the conversation kit"];
// The five fixed chat cases (SPEC 6.4): code text, so never labelled "AI-generated".
const FIXED = ["REFUSAL_INPUT", "MODEL_UNAVAILABLE", "CONTENT_FILTERED", "OUTPUT_CHECK_FAILED", "USAGE_LIMIT_HOURLY", "USAGE_LIMIT_DAILY"];

type Turn = { role: "user" | "assistant"; text: string; ai?: boolean; turnId?: number; button?: string | null; sources?: ChatSource[]; table?: ChatTable | null };

/** "Ask" (SPEC v1.7 6.1): the chat side panel opened from the top bar on every page, no scrim, so the page stays usable.
 *  Model answers are labelled "AI-generated" with their sources under them (6.2); fixed messages have no label.
 *  "AI draft" is only for content waiting for the manager's confirmation. Chat never changes the page: navigation and
 *  hand-offs that are not built yet come back as one "Go to" link the manager clicks. */
export function AssistantDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { teamId, refresh, m } = useTeam();
  const path = usePathname();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const fixed = new Set(FIXED.map((k) => m(k)));
    api.chatHistory(teamId)
      .then((h) => setTurns(h.map((t) => ({ ...t, ai: t.role === "assistant" && !fixed.has(t.text) }))))
      .catch(() => setTurns([]));
  }, [teamId, m]);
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
      setTurns((t) => [...t, { role: "assistant", text: r.reply, ai: r.ai, turnId: r.turn_id, button: r.button, sources: r.sources, table: r.table }]);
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
      aria-label="Ask"
      className="settle fixed inset-y-0 right-0 z-40 flex w-full max-w-[380px] flex-col border-l border-line bg-surface"
    >
      <div className="flex items-start gap-3 border-b border-line px-5 py-4">
        <div>
          <h2 className="t-panel">Ask</h2>
          <p className="t-caption text-muted">{m("ASK_HEADER")}</p>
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
              {t.ai && <span className="t-caption mb-1 block text-muted">AI-generated</span>}
              {t.text}
              {!!t.table?.length && <ChatTableView rows={t.table} />}
              {t.button && SCREENS[t.button] && (
                <Link href={SCREENS[t.button].href} onClick={onClose} className="t-small mt-2 block font-semibold text-action underline">
                  Go to {SCREENS[t.button].name}
                </Link>
              )}
              {!!t.sources?.length && <Sources sources={t.sources} onClose={onClose} />}
              {t.ai && t.turnId && <Feedback kind="chat" refId={t.turnId} className="mt-1.5" />}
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

/** SPEC 6.2: numbers and history open their page; Gallup passages are collapsed and show one or two sentences. */
/** A small table the model asked for; every value comes from code (tool results at display rounding). */
function ChatTableView({ rows }: { rows: ChatTable }) {
  // In the narrow panel, a column that holds the same value on every row (e.g. the item of a trend) is left out
  const all = Object.keys(rows[0]);
  const cols = rows.length > 1 ? all.filter((c) => rows.some((r) => r[c] !== rows[0][c])) : all;
  return (
    <div className="mt-2 overflow-x-auto">
      <table className="t-caption w-full whitespace-nowrap tabular-nums">
        <thead>
          <tr className="border-b border-line text-left text-muted">
            {cols.map((c) => (
              <th key={c} className="py-1 pr-3 font-semibold">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-line last:border-0">
              {cols.map((c) => (
                <td key={c} className="py-1 pr-3">
                  {r[c] ?? "—"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Sources({ sources, onClose }: { sources: ChatSource[]; onClose: () => void }) {
  return (
    <div className="t-caption mt-2 space-y-1 border-t border-line pt-2 text-muted">
      {sources.map((s, i) =>
        s.kind === "gallup" ? (
          <details key={i}>
            <summary className="cursor-pointer">{s.label}</summary>
            <p className="mt-1">{s.excerpt}</p>
          </details>
        ) : s.screen && SCREENS[s.screen] ? (
          <Link key={i} href={SCREENS[s.screen].href} onClick={onClose} className="block underline hover:text-action">
            {s.label}
          </Link>
        ) : (
          <p key={i}>{s.label}</p>
        ),
      )}
    </div>
  );
}
