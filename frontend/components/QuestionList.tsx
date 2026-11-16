"use client";

import { useState } from "react";
import type { QuestionRow } from "@/lib/api";

/** The meeting's question list (user request 2026-11-16): one list from the kit, last time's follow-ups and the
 *  team's form, ticked and ordered by the manager (step 2), then marked asked with a short note in the meeting
 *  (step 5). Every change is saved as a new version by `save_question_list`; nothing here calls a model. */

const SOURCE: Record<QuestionRow["source"], string> = { team: "From the team", follow_up: "Last time", ai: "Kit" };

export function SourceTag({ source }: { source: QuestionRow["source"] }) {
  return (
    <span className={`t-caption shrink-0 rounded-full px-2 py-0.5 font-semibold ${source === "team" ? "bg-tint text-ink" : "bg-soft text-muted"}`}>
      {SOURCE[source]}
    </span>
  );
}

const body = (rows: QuestionRow[]) => ({ questions: rows.map(({ text, ask, asked, note }) => ({ text, ask, asked, note })) });

/** Step 2: tick and order. The ticked ones come first, in the order they will be asked. */
export function QuestionPicker({ rows, onSave }: { rows: QuestionRow[]; onSave: (b: ReturnType<typeof body>) => unknown }) {
  const save = (next: QuestionRow[]) => onSave(body(next));
  const move = (i: number, d: -1 | 1) => {
    const next = [...rows];
    [next[i], next[i + d]] = [next[i + d], next[i]];
    save(next);
  };
  return (
    <ul className="space-y-2">
      {rows.map((q, i) => (
        <li key={q.text} className={`flex items-start gap-3 rounded-lg border p-3 ${q.ask ? "border-brand bg-tint/30" : "border-line"}`}>
          <input
            type="checkbox"
            checked={q.ask}
            onChange={() => save(rows.map((x, j) => (j === i ? { ...x, ask: !x.ask } : x)))}
            aria-label={`Ask in the meeting: ${q.text}`}
            className="mt-1 size-5 shrink-0 cursor-pointer accent-[var(--brand)]"
          />
          <span className="min-w-0 flex-1">
            <span className="voice">{q.text}</span>
            <span className="mt-1 flex">
              <SourceTag source={q.source} />
            </span>
          </span>
          <span className="flex shrink-0 flex-col">
            <button type="button" disabled={i === 0} onClick={() => move(i, -1)} aria-label={`Move up: ${q.text}`} className="press min-h-8 min-w-8 cursor-pointer rounded text-muted hover:bg-soft disabled:cursor-default disabled:opacity-30">
              ↑
            </button>
            <button type="button" disabled={i === rows.length - 1} onClick={() => move(i, 1)} aria-label={`Move down: ${q.text}`} className="press min-h-8 min-w-8 cursor-pointer rounded text-muted hover:bg-soft disabled:cursor-default disabled:opacity-30">
              ↓
            </button>
          </span>
        </li>
      ))}
    </ul>
  );
}

/** In the meeting (step 5): only the ticked questions; mark each asked and jot what the team said. "Add to the
 *  notes" copies the answers into the meeting notes under each question, so organizing the notes keeps them together. */
export function QuestionRunner({
  rows,
  onSave,
  onAddToNotes,
  readOnly,
}: {
  rows: QuestionRow[];
  onSave: (b: ReturnType<typeof body>) => unknown;
  onAddToNotes?: (text: string) => void;
  readOnly?: boolean;
}) {
  const ticked = rows.filter((q) => q.ask);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const noteOf = (q: QuestionRow) => notes[q.text] ?? q.note;
  const save = (text: string, patch: Partial<QuestionRow>) => onSave(body(rows.map((q) => (q.text === text ? { ...q, note: noteOf(q), ...patch } : q))));
  const answered = ticked.filter((q) => noteOf(q).trim());
  if (!ticked.length) return null;
  return (
    <div>
      <ol className="space-y-3">
        {ticked.map((q, i) => (
          <li key={q.text} className="rounded-lg border border-line p-3">
            <div className="flex items-start gap-3">
              <span className="t-small mt-0.5 font-semibold text-muted">{i + 1}</span>
              <span className="min-w-0 flex-1">
                <span className={`voice ${q.asked ? "text-muted line-through decoration-1" : ""}`}>{q.text}</span>
                <span className="mt-1 flex">
                  <SourceTag source={q.source} />
                </span>
              </span>
              <label className="t-small flex shrink-0 cursor-pointer items-center gap-1.5 font-semibold">
                <input type="checkbox" disabled={readOnly} checked={q.asked} onChange={() => save(q.text, { asked: !q.asked })} className="size-5 cursor-pointer accent-[var(--brand)]" />
                Asked
              </label>
            </div>
            {!readOnly && (
              <input
                value={noteOf(q)}
                onChange={(e) => setNotes({ ...notes, [q.text]: e.target.value })}
                onBlur={() => noteOf(q) !== q.note && save(q.text, noteOf(q).trim() ? { asked: true } : {})} // an answer means it was asked
                placeholder="What the team said (optional)"
                aria-label={`What the team said about: ${q.text}`}
                className="t-small mt-2 w-full px-3 py-1.5"
              />
            )}
          </li>
        ))}
      </ol>
      {onAddToNotes && answered.length > 0 && !readOnly && (
        <button
          type="button"
          onClick={() => onAddToNotes(answered.map((q) => `${q.text}\n${noteOf(q).trim()}`).join("\n\n"))}
          className="press t-small mt-3 cursor-pointer rounded-lg border border-brand px-3 py-1.5 font-semibold text-action hover:bg-tint"
        >
          Add these answers to the meeting notes
        </button>
      )}
    </div>
  );
}
