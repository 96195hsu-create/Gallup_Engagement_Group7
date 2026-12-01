import { readAnswer } from "@/lib/answers";

const WORD: Record<string, string> = { Yes: "bg-rise-bg text-rise", Partially: "bg-fall-bg text-fall", No: "bg-chip text-ink" };

/** A team answer: the score out of 5 on a five-part bar, or the word of a review from before the scale. */
export function TeamScore({ text, large = false }: { text?: string; large?: boolean }) {
  const a = readAnswer(text);
  if (a.score)
    return (
      <span className="inline-flex items-center gap-3">
        <FiveBar score={a.score} />
        <span className="whitespace-nowrap">
          <span className={`font-bold ${large ? "text-[1.75rem] leading-none" : "text-[1.125rem]"}`}>{a.score}</span> / 5
        </span>
      </span>
    );
  return a.word ? <span className={`rounded-full px-3 py-0.5 font-semibold ${WORD[a.word]}`}>{a.word}</span> : <span>—</span>;
}

/** Five parts filled up to the score (display only; the number beside it is the back end's). */
export function FiveBar({ score }: { score: string }) {
  return (
    <span className="inline-flex gap-1" role="img" aria-label={`${score} of 5`}>
      {[0, 1, 2, 3, 4].map((i) => (
        <span key={i} className="h-3 w-5 overflow-hidden rounded-sm bg-chip">
          <span className="block h-3 bg-brand" style={{ width: `${Math.max(0, Math.min(1, Number(score) - i)) * 100}%` }} />
        </span>
      ))}
    </span>
  );
}
