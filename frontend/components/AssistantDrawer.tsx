"use client";

import { Feedback } from "@/components/Feedback";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, SCREENS, type ChatSource, type ChatTable } from "@/lib/api";
import { HREF, NAME, type Screen } from "@/lib/flow";
import { useTeam } from "@/lib/team";
import { ChevronIcon } from "@/components/ui";

const SCREEN_OF_PATH: Record<string, string> = {
  "/": "dashboard", "/overview": "overview", "/results": "1", "/kit": "2", "/meeting": "3", "/track": "track", "/review": "4", "/scores": "scores", "/history": "history",
};
// UX review item 12: three questions that fit the page the manager is on (asked as written; the answer is checked as usual)
const SUGGESTIONS: Record<string, string[]> = {
  "/": ["How did our engagement change since the last survey?", "Which items are our strengths?", "What should I do next?"],
  "/results": ["How were the three items picked?", "How do we compare with other teams in this company?", "Which items dropped since the last survey?"],
  "/kit": ["How should I open the team conversation?", "What does Gallup suggest for our items to improve?", "How long should the meeting be?"],
  "/invite": ["What should the invitation say?", "When is a good time to meet?", "What happens after I send it?"],
  "/input": ["How do I get the team to answer the form?", "Why are answers hidden until 4 people reply?", "What do I do with the team's questions?"],
  "/meeting": ["How do I write a good commitment?", "What does Gallup suggest for our items to improve?", "What did we agree last time?"],
  "/track": ["Which commitments are due soon?", "What is still not started?", "How do I follow up without micromanaging?"],
  "/review": ["What did the team promise this cycle?", "How did our items to improve change?", "What should we do in the next cycle?"],
  "/history": ["What did we work on before?", "Which items came up more than once?", "How has overall engagement changed over the years?"],
  "/scores": ["Which items changed most since the last survey?", "Show the overall engagement trend", "Which items are behind most teams in this company?"],
};
// The message box says what fits the page the manager is on (user request 2026-11-17)
const PLACEHOLDER: Record<string, string> = {
  "/": "Ask about your team and this cycle…",
  "/overview": "Ask about the survey results…",
  "/results": "Ask about your results and the three items…",
  "/kit": "Ask about planning the team meeting…",
  "/invite": "Ask about inviting the team…",
  "/input": "Ask about the team’s questions…",
  "/meeting": "Ask about the meeting and the commitments…",
  "/track": "Ask about your commitments and reminders…",
  "/review": "Ask about the review with the team…",
  "/history": "Ask about earlier cycles and decisions…",
  "/scores": "Ask about your scores over the years…",
};

// Which page the suggested questions belong to, so the manager sees they fit this step (user request 2026-11-17)
const PAGE_LABEL: Record<string, string> = {
  "/": "Home", "/history": "Decision history", "/scores": "Score record",
  "/overview": "Survey overview",
  ...Object.fromEntries(Object.entries(HREF).map(([n, href]) => [href, NAME[Number(n) as Screen]])),
};

/** The three questions for this page: a label naming the page, then one full-width button per question. */
function Suggestions({ path, onAsk, asked = [], next = [] }: { path: string; onAsk: (q: string) => void; asked?: string[]; next?: string[] }) {
  const key = SUGGESTIONS[path] ? path : "/";
  // never offer a question already asked; the last answer's own next questions come first (user request 2026-11-17)
  const seen = new Set(asked.map((q) => q.trim().toLowerCase()));
  const list = [...next, ...SUGGESTIONS[key]].filter((q, i, all) => !seen.has(q.trim().toLowerCase()) && all.indexOf(q) === i).slice(0, 4);
  // foldable, so a long conversation keeps its room (user request 2026-11-17)
  const [open, setOpen] = useState(true);
  if (!list.length) return null;
  return (
    <div>
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="t-small mb-2 flex w-full cursor-pointer items-center gap-2 text-left text-muted">
        Questions for
        <span className="rounded-full bg-tint px-2.5 py-0.5 font-semibold text-action">{PAGE_LABEL[key]}</span>
        <ChevronIcon className={`ml-auto ${open ? "-rotate-90" : "rotate-90"}`} />
        <span className="sr-only">{open ? "Hide the questions" : "Show the questions"}</span>
      </button>
      <div className={`space-y-2 ${open ? "" : "hidden"}`}>
        {list.map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => onAsk(q)}
            className="press flex w-full cursor-pointer items-center gap-3 rounded-lg border border-line border-l-4 border-l-brand bg-surface px-3 py-2.5 text-left hover:bg-tint/50"
          >
            <span className="flex-1">{q}</span>
            <span aria-hidden className="text-action">→</span>
          </button>
        ))}
      </div>
    </div>
  );
}

// The five fixed chat cases (SPEC 6.4): code text, so never labelled "AI-generated".
const FIXED = ["REFUSAL_INPUT", "MODEL_UNAVAILABLE", "CONTENT_FILTERED", "OUTPUT_CHECK_FAILED", "USAGE_LIMIT_HOURLY", "USAGE_LIMIT_DAILY"];

// "Go to" buttons that jump to a part of a page ("<screen>#<anchor>" from the back end, user request 2026-11-17)
const PLACE_NAME: Record<string, string> = {
  "1#part-goal": "the business goal", "1#part-items": "the three items", "1#part-still-open": "what is still open",
  "track#part-statuses": "the commitment statuses", "track#part-reminders": "the reminders", "3#part-first-review": "the first review date", "track#part-review-date": "the review date",
  "4#part-statuses": "the review statuses", "4#part-answers": "the team's answers", "4#part-evidence": "the evidence",
  "4#part-summary": "the review summary",
};

/** An answer made easy to scan: "- " lines become a list, "1. " lines a numbered list, "#" lines a heading, and
 *  **words** are highlighted (a marker, not bold). Plain text otherwise; nothing is run as HTML. */
function RichText({ text }: { text: string }) {
  const inline = (line: string) =>
    line.split(/\*\*(.+?)\*\*/g).map((part, i) =>
      i % 2 ? (
        <mark key={i} className="rounded bg-tint px-1 text-ink">
          {part}
        </mark>
      ) : (
        part
      ),
    );
  const blocks: React.ReactNode[] = [];
  let list: { ordered: boolean; items: string[] } | null = null;
  const flush = () => {
    if (!list) return;
    const Tag = list.ordered ? "ol" : "ul";
    blocks.push(
      <Tag key={blocks.length} className={`my-1.5 space-y-1.5 pl-5 ${list.ordered ? "list-decimal" : "list-disc marker:text-brand"}`}>
        {list.items.map((it, i) => (
          <li key={i}>{inline(it)}</li>
        ))}
      </Tag>,
    );
    list = null;
  };
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    const bullet = /^[-•*]\s+(.*)/.exec(line);
    const num = /^\d+[.)]\s+(.*)/.exec(line);
    if (bullet || num) {
      const ordered = Boolean(num);
      if (list && list.ordered !== ordered) flush();
      list ??= { ordered, items: [] };
      list.items.push((bullet ?? num)![1]);
      continue;
    }
    flush();
    if (!line) continue;
    const head = /^#{1,4}\s+(.*)/.exec(line);
    blocks.push(
      head ? (
        <p key={blocks.length} className="t-panel mt-2 first:mt-0">
          {inline(head[1])}
        </p>
      ) : (
        <p key={blocks.length} className="my-1 first:mt-0">
          {inline(line)}
        </p>
      ),
    );
  }
  flush();
  return <>{blocks}</>;
}

type Turn = { role: "user" | "assistant"; text: string; cycleId?: number | null; page?: string | null; thread?: number | null; ai?: boolean; turnId?: number; button?: string | null; sources?: ChatSource[]; table?: ChatTable | null; followUps?: string[] };

const MAX_CHARS = 1000; // the same limit as the back end (config.CHAT_MAX_CHARS)

/** "Ask" (SPEC v1.7 6.1): the chat side panel opened from the top bar on every page, no scrim, so the page stays usable.
 *  Model answers are labelled "AI-generated" with their sources under them (6.2); fixed messages have no label.
 *  "AI draft" is only for content waiting for the manager's confirmation. Chat never changes the page: navigation and
 *  hand-offs that are not built yet come back as one "Go to" link the manager clicks. */
export function AssistantDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { teamId, refresh, m, state } = useTeam();
  const path = usePathname();
  const cycleId = state?.cycle.cycle_id ?? null;
  // every turn of the team; the panel shows one conversation: this cycle, one page, one thread (user 2026-11-24)
  const [all, setAll] = useState<Turn[]>([]);
  const [view, setView] = useState<{ page: string; thread: number; cycleId: number | null } | null>(null);
  const [earlierOpen, setEarlierOpen] = useState(false);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const fixed = new Set(FIXED.map((k) => m(k)));
    api.chatHistory(teamId)
      .then((h) => setAll(h.map((t) => ({ role: t.role, text: t.text, cycleId: t.cycle_id, page: t.page, thread: t.thread, ai: t.role === "assistant" && !fixed.has(t.text) }))))
      .catch(() => setAll([]));
  }, [teamId, m]);
  const latestThread = (page: string) => Math.max(1, ...all.filter((t) => t.cycleId === cycleId && t.page === page).map((t) => t.thread ?? 1));
  // Opening the panel shows this page's latest conversation. While it is open, moving to another page does not swap
  // it out (option A): a line offers that page's chat instead.
  const wasOpen = useRef(false);
  useEffect(() => {
    const id = requestAnimationFrame(() => {
      if (open && !wasOpen.current) {
        setView({ page: path, thread: latestThread(path), cycleId });
        setEarlierOpen(false);
      }
      wasOpen.current = open;
    });
    return () => cancelAnimationFrame(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);
  const shown = view ?? { page: path, thread: latestThread(path), cycleId };
  const turns = all.filter((t) => (t.cycleId ?? null) === shown.cycleId && (t.page ?? "") === shown.page && (t.thread ?? 1) === shown.thread);
  const readOnly = shown.cycleId !== cycleId;
  const setTurns = (f: (t: Turn[]) => Turn[]) => setAll((a) => [...a, ...f([]).map((t) => ({ ...t, cycleId: shown.cycleId, page: shown.page, thread: shown.thread }))]);
  // the other conversations: this cycle's other pages and threads, then earlier cycles and older chats
  const others = (() => {
    const groups = new Map<string, { page: string | null; thread: number; cycleId: number | null; count: number; first: string }>();
    for (const t of all) {
      const key = `${t.cycleId}|${t.page}|${t.thread ?? 1}`;
      if ((t.cycleId ?? null) === shown.cycleId && (t.page ?? "") === shown.page && (t.thread ?? 1) === shown.thread) continue;
      const g = groups.get(key) ?? { page: t.page ?? null, thread: t.thread ?? 1, cycleId: t.cycleId ?? null, count: 0, first: t.text };
      if (t.role === "user") g.count += 1;
      groups.set(key, g);
    }
    return [...groups.values()].reverse();
  })();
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
      const r = await api.chat(teamId, message, SCREEN_OF_PATH[shown.page] ?? "1", shown.page, shown.thread);
      setTurns((t) => [...t, { role: "assistant", text: r.reply, ai: r.ai, turnId: r.turn_id, button: r.button, sources: r.sources, table: r.table, followUps: r.follow_ups ?? [] }]);
      await refresh();
    } catch {
      setTurns((t) => [...t, { role: "assistant", text: m("MODEL_UNAVAILABLE") }]);
    } finally {
      setBusy(false);
    }
  }

  if (!open) return null;
  return (
    <>
    {/* smaller screens: no room to sit beside the page, so it is a layer over a dimmed page; a click there closes it */}
    <div className="fixed inset-0 z-30 bg-ink/30 xl:hidden" onClick={onClose} aria-hidden />
    <aside
      role="dialog"
      aria-label="Ask"
      className="settle fixed inset-y-0 right-0 z-40 flex w-full max-w-[400px] flex-col border-l border-line bg-surface 2xl:max-w-[440px]"
    >
      <div className="flex items-start gap-3 border-b border-line px-5 py-4">
        <h2 className="t-panel">Ask</h2>
        <span className="t-small mt-1 rounded-full bg-tint px-2.5 py-0.5 font-semibold text-action">{readOnly ? "Earlier chat" : PAGE_LABEL[shown.page] ?? "Home"}</span>
        {turns.length > 0 && !readOnly && (
          <button
            type="button"
            onClick={() => setView({ page: shown.page, thread: latestThread(shown.page) + 1, cycleId })}
            className="press t-small ml-auto min-h-9 cursor-pointer rounded-lg border border-line px-3 font-semibold hover:bg-soft"
          >
            + New chat
          </button>
        )}
        <button type="button" onClick={onClose} aria-label="Close the assistant" className={`${turns.length > 0 && !readOnly ? "" : "ml-auto "}cursor-pointer rounded-lg p-2 hover:bg-page`}>
          <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden>
            <path d="M3 3l8 8M11 3l-8 8" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
          </svg>
        </button>
      </div>

      {(path !== shown.page || readOnly) && (
        <div className="flex flex-wrap items-center gap-2 border-b border-line bg-tint/50 px-4 py-2.5">
          <span className="flex-1">{readOnly ? "This chat is from an earlier cycle." : `You’re now on ${PAGE_LABEL[path] ?? "another page"}.`}</span>
          <button
            type="button"
            onClick={() => setView({ page: path, thread: latestThread(path), cycleId })}
            className="press t-small min-h-9 cursor-pointer rounded-lg border border-action bg-surface px-3 font-semibold text-action hover:bg-tint"
          >
            Switch to its chat
          </button>
        </div>
      )}
      {others.length > 0 && (
        <div className="border-b border-line px-4 py-2">
          <button type="button" onClick={() => setEarlierOpen(!earlierOpen)} aria-expanded={earlierOpen} className="t-small flex w-full cursor-pointer items-center gap-2 font-semibold text-action">
            Earlier chats · {others.length}
            <ChevronIcon className={`ml-auto ${earlierOpen ? "-rotate-90" : "rotate-90"}`} />
          </button>
          {earlierOpen && (
            <ul className="mt-2 max-h-48 space-y-1 overflow-y-auto">
              {others.map((g) => (
                <li key={`${g.cycleId}|${g.page}|${g.thread}`}>
                  <button
                    type="button"
                    onClick={() => {
                      setView({ page: g.page ?? "", thread: g.thread, cycleId: g.cycleId });
                      setEarlierOpen(false);
                    }}
                    className="flex w-full cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 text-left hover:bg-soft"
                  >
                    <span className="t-small shrink-0 rounded-full bg-soft px-2 py-0.5 font-semibold">
                      {g.cycleId === cycleId && g.page ? PAGE_LABEL[g.page] ?? g.page : "Earlier cycle"}
                    </span>
                    <span className="min-w-0 flex-1 truncate">{g.first}</span>
                    <span className="t-small shrink-0 text-muted">{g.count} asked</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      <div className="flex-1 space-y-3 overflow-y-auto px-4 py-4 leading-relaxed" aria-live="polite">
        {turns.length === 0 && !readOnly && <Suggestions path={shown.page} onAsk={send} />}
        {turns.map((t, i) => (
          <div key={i} className={`flex ${t.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[92%] rounded-xl px-4 py-3 ${t.role === "user" ? "whitespace-pre-wrap bg-action text-white" : "bg-page"}`}>
              {t.ai && <span className="t-small mb-1 block text-muted">AI-generated</span>}
              {t.role === "assistant" ? <RichText text={t.text} /> : t.text}
              {!!t.table?.length && <ChatTableView rows={t.table} />}
              {t.button && SCREENS[t.button.split("#")[0]] && (
                <Link
                  href={`${SCREENS[t.button.split("#")[0]].href}${t.button.includes("#") ? `#${t.button.split("#")[1]}` : ""}`}
                  onClick={onClose}
                  className="press mt-3 inline-flex min-h-10 items-center gap-2 rounded-lg border-2 border-action bg-surface px-3 font-semibold text-action hover:bg-tint"
                >
                  Go to {PLACE_NAME[t.button] ?? SCREENS[t.button.split("#")[0]].name} <span aria-hidden>→</span>
                </Link>
              )}
              {!!t.sources?.length && <Sources sources={t.sources} onClose={onClose} />}
              {/* UX review item 19: a fixed "can't answer" message still points somewhere useful */}
              {t.role === "assistant" && !t.ai && !t.button && (
                <span className="mt-2 flex flex-wrap gap-x-3 font-semibold">
                  <Link href="/results" onClick={onClose} className="text-action underline">
                    Open the results
                  </Link>
                  <Link href="/track" onClick={onClose} className="text-action underline">
                    Open the plan
                  </Link>
                </span>
              )}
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

      {turns.length > 0 && !busy && !readOnly && (
        <div className="border-t border-line bg-soft px-4 pb-3 pt-3">
          <Suggestions
            path={shown.page}
            onAsk={send}
            asked={turns.filter((t) => t.role === "user").map((t) => t.text)}
            next={[...turns].reverse().find((t) => t.role === "assistant")?.followUps ?? []}
          />
        </div>
      )}
      {/* the input on white under a rule, so it never blends into the suggested questions above it */}
      {!readOnly && <form onSubmit={(e) => { e.preventDefault(); send(text); }} className="flex gap-2 border-t border-line bg-surface px-4 pb-8 pt-4">
        <input ref={input} value={text} onChange={(e) => setText(e.target.value)} placeholder={PLACEHOLDER[shown.page] ?? PLACEHOLDER["/"]} maxLength={MAX_CHARS} aria-label="Message" className="min-h-12 min-w-0 flex-1 bg-surface px-3 text-[1rem]" />
        {/* shown only near the limit */}
        {text.length >= MAX_CHARS * 0.9 && <span className={`t-caption self-center tabular-nums ${text.length >= MAX_CHARS ? "font-bold text-flag" : "text-muted"}`}>{text.length} / {MAX_CHARS}</span>}
        <button type="submit" className="press min-h-12 cursor-pointer rounded-lg bg-action px-5 font-semibold text-white hover:bg-action-hover">
          Send
        </button>
      </form>}
    </aside>
    </>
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
      <table className="t-small w-full whitespace-nowrap tabular-nums">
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
    <div className="t-small mt-2 space-y-1 border-t border-line pt-2 text-muted">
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
