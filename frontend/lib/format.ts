// Display helpers. They only read values the backend already formatted; no statistic is computed here.

export type ChangeKind = "rise" | "fall" | "flag" | "none";

/** Colour rule D: green rose; yellow fell less than 0.15 or no change; red when the backend flags a decline. */
export function changeKind(change: string | null | undefined, decline = false): ChangeKind {
  if (decline) return "flag";
  if (!change || change === "—") return "none";
  return change.startsWith("+") ? "rise" : "fall";
}

/** "−0.17" → "0.17": the chip shows the arrow, so the sign is not repeated. */
export function unsigned(change: string): string {
  return change.replace(/^[+−-]/, "");
}

/** "2026-Annual" → "2026" */
export function year(surveyId: string): string {
  return surveyId.replace("-Annual", "");
}

/** "71st (Middle)" → ["71st", "Middle"]; bands are plain text (rule N). */
export function splitPercentile(text: string | null | undefined): [string, string] {
  const m = /^(\S+) \((\w+)\)$/.exec(text ?? "");
  return m ? [m[1], m[2]] : [text ?? "—", ""];
}

export const LEVEL_ORDER = ["basic", "individual", "teamwork", "growth"] as const;
export const LEVEL_NAME: Record<string, string> = {
  basic: "Basic needs",
  individual: "Individual contribution",
  teamwork: "Teamwork",
  growth: "Growth",
};
export const LEVEL_RANGE: Record<string, string> = {
  basic: "Q01–02",
  individual: "Q03–06",
  teamwork: "Q07–10",
  growth: "Q11–12",
};

/** Days from `from` to `to` (ISO dates), for due countdowns. Calendar arithmetic, not a statistic. */
export function daysBetween(from: string, to: string): number {
  return Math.round((Date.parse(to) - Date.parse(from)) / 86_400_000);
}

/** The day after `today` (YYYY-MM-DD): meetings and form closing dates must be after today. */
export function tomorrow(today: string | undefined) {
  if (!today) return undefined;
  const d = new Date(`${today}T00:00:00`);
  d.setDate(d.getDate() + 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
