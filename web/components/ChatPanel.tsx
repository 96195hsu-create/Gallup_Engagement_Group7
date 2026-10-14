"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, SCREENS } from "@/lib/api";
import { useTeam } from "@/lib/team";

const SCREEN_OF_PATH: Record<string, string> = {
  "/": "dashboard", "/results": "1", "/kit": "2", "/meeting": "3", "/review": "4", "/scores": "scores", "/history": "history",
};

const SUGGESTIONS: Record<string, string[]> = {
  "/kit": ["What should I ask about Q02?", "Why did Q02 drop?"],
  default: ["Tell me about Q02", "Why did Q02 drop?", "Open the conversation kit"],
};

export function ChatPanel() {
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
    void end.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns, busy]);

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
      input.current?.focus();
    }
  }

  const heading = path === "/kit" ? "Adjust the kit" : path === "/meeting" || path === "/review" ? "Follow-up help" : "Ask about these results";
  const suggestions = SUGGESTIONS[path] ?? SUGGESTIONS.default;

  return (
    <aside className="flex w-[340px] shrink-0 flex-col border-l border-line bg-surface">
      <div className="px-5 pb-2 pt-7">
        <h2 className="t-headline">{heading}</h2>
        <p className="t-caption mt-0.5 text-muted">About this team only. It won&apos;t guess why scores changed.</p>
      </div>

      <div className="flex-1 space-y-1.5 overflow-y-auto px-4 py-4 text-[0.875rem] leading-[1.4]">
        {turns.length === 0 && (
          <div className="space-y-2">
            {suggestions.map((q) => (
              <button
                key={q}
                onClick={() => send(q)}
                className="press t-small block w-full rounded-xl border border-line px-3.5 py-2.5 text-left hover:bg-ground"
              >
                {q}
              </button>
            ))}
          </div>
        )}
        {turns.map((t, i) => {
          const user = t.role === "user";
          const nextSame = turns[i + 1]?.role === t.role;
          return (
            <div key={i} className={`settle flex ${user ? "justify-end" : "justify-start"} ${nextSame ? "" : "pb-2"}`}>
              <div
                className={`max-w-[86%] whitespace-pre-wrap rounded-[18px] px-3.5 py-2 ${
                  user ? `bg-action text-white ${nextSame ? "" : "rounded-br-[6px]"}` : `bg-fill ${nextSame ? "" : "rounded-bl-[6px]"}`
                }`}
              >
                {t.text}
                {t.button && SCREENS[t.button] && (
                  <Link href={SCREENS[t.button].href} className="press t-small mt-2 block w-fit rounded-full bg-white px-3 py-1 font-medium text-action">
                    Go to {SCREENS[t.button].name}
                  </Link>
                )}
              </div>
            </div>
          );
        })}
        {busy && (
          <div className="settle flex" aria-label="The assistant is writing">
            <div className="flex gap-1 rounded-[18px] rounded-bl-[6px] bg-fill px-4 py-3">
              {[0, 1, 2].map((d) => (
                <span key={d} className="h-1.5 w-1.5 rounded-full bg-muted" style={{ animation: `pulse-dot 1.2s ${d * 0.15}s infinite` }} />
              ))}
            </div>
          </div>
        )}
        <div ref={end} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(text);
        }}
        className="flex items-center gap-2 p-3"
      >
        <input
          ref={input}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Ask about your team's results"
          aria-label="Message"
          className="t-small flex-1 rounded-full px-4 py-2.5"
        />
        <button
          aria-label="Send"
          className="press flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-action text-white hover:bg-[#0058b0]"
        >
          <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden>
            <path d="M7 12V2M7 2L2.5 6.5M7 2l4.5 4.5" stroke="currentColor" strokeWidth="1.8" fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
      </form>
    </aside>
  );
}
