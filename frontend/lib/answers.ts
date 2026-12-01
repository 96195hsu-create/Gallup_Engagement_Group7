/** The review's two answers as they are stored (backend core/team_check.py): "4.25 of 5", "4 of 5. A note", or from
 *  before 2026-11-30 "Partially. A note". */
export interface TeamAnswer { score: string; word: string; note: string }

export function readAnswer(text?: string): TeamAnswer {
  const t = (text ?? "").trim();
  const m = /^([1-5](?:\.\d\d)?) of 5(?:\.\s*([\s\S]*))?$/.exec(t);
  if (m) return { score: m[1], word: "", note: m[2] ?? "" };
  const [choice, ...rest] = t.split(". ");
  return ["Yes", "Partially", "No"].includes(choice.replace(/\.$/, "")) ? { score: "", word: choice.replace(/\.$/, ""), note: rest.join(". ") } : { score: "", word: "", note: t };
}
