// Typed client for the FastAPI backend (proxied at /api by next.config.ts).
// Every number arrives pre-formatted by the backend; the UI never computes statistics.

export type Band = "High" | "Middle" | "Low" | null;

export interface Team {
  team_id: string;
  team_name: string;
  department_name: string;
  department_type: string;
}

export interface TeamState {
  team: Team & { headcount: number; manager_name: string };
  demo_today: string;
  cycle: { cycle_id: number; cycle_number: number; step: number; next_review_date: string | null };
  goal: { metric_id: string; label: string; baseline: string | null; baseline_period: string | null; set_on: string } | null;
  survey: { survey_id: string; n: number; eligible: number };
  new_survey_notice: string | null;
  next_value: string | null; // "Next value: 2027 survey" (SPEC v1.7 6.4 NEXT_VALUE)
  // all eight KPIs; `available` false = grey in the goal selector with `note` (KPI_NOT_AVAILABLE)
  metrics: { metric_id: string; label: string; better: string; available: boolean; note: string | null }[];
}

export interface Member {
  member_id: number;
  display_name: string;
  is_manager: boolean;
}

export interface ItemRow {
  item_id: string;
  label: string;
  text: string;
  level: string | null;
  manager_driven: boolean;
  mean: string;
  prev_mean: string | null;
  change: string;
  percentile: number | null;
  percentile_text: string;
  band: Band;
  n: number;
  decline: boolean;
  rank_mean: string | null;
  rank_pct: string | null;
  combined: string | null;
}

export interface CardRow extends ItemRow {
  role: "strength" | "opportunity";
  decided_by: string;
  tied_with: string[];
  why: string;
  why_source: string;
  goal_context: string | null;
}

export interface Results {
  survey_id: string;
  n: number;
  eligible: number;
  response_rate: string | null;
  hidden: boolean;
  hidden_message?: string;
  synthetic_benchmark_note: string;
  levels_note: string;
  overall?: { mean: string; prev_mean: string | null; change: string; percentile: number | null; percentile_text: string; band: Band };
  cards?: CardRow[];
  explanation?: string | null; // the model's explanation of the ranking rule (AI draft); null in the fallback
  items?: ItemRow[];
  levels?: { level: string; name: string; question: string; items: string[]; mean: string; prev_mean: string | null; change: string; lowest_item: string | null }[];
}

export interface Scores {
  items: { item_id: string; label: string; level: string | null }[];
  years: {
    survey_id: string;
    n: number;
    eligible: number;
    hidden: boolean;
    response_rate: string | null;
    overall: string | null;
    overall_change: string | null;
    overall_percentile: number | null;
    overall_percentile_text: string | null;
    overall_band: Band;
    items: Record<string, { mean: string; change: string; decline: boolean; percentile: number | null; percentile_text: string; band: Band }>;
    levels: Record<string, string>;
  }[];
  kpis: { metric_id: string; label: string; better: string; values: { period_id: string; value: string; raw: string; change: string | null; verdict: "better" | "worse" | "same" | null }[] }[];
  evidence_note: string;
  hidden_message: string;
}

export interface History {
  cycles: {
    cycle_id: number;
    cycle_number: number;
    step: number;
    status: string;
    started_on: string;
    closed_on: string | null;
    next_review_date: string | null;
    goals: { metric_id: string; label: string; set_on: string; replaced_on: string | null }[];
    records: { record_id: number; kind: string; version: number; confirmed_on: string }[];
  }[];
  past_decisions: {
    decision_id: string;
    decision_date: string;
    issue_focus: string;
    summary: string;
    intervention: string;
    outcome_assessment: string;
    notes: string;
    action?: { action_title: string; owner: string; status: string; due_date: string } | null;
    followups?: { followup_date: string; outcome_status: string; qualitative_feedback: string }[];
    reason: { survey: string; team: string; org: string; gap: string; n: number } | null;
  }[];
}

export interface ActionResult {
  ok: boolean;
  message: string | null;
  go_to_screen: number | null;
  step: number | null;
  not_built?: boolean;
}

/** status 0 = the server could not be reached; otherwise the HTTP status. */
export class ApiError extends Error {
  constructor(public status: number) {
    super(`API ${status}`);
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
      cache: "no-store",
    });
  } catch {
    throw new ApiError(0);
  }
  if (!res.ok) throw new ApiError(res.status);
  return res.json() as Promise<T>;
}

export function errorText(e: unknown): string {
  return e instanceof ApiError && e.status >= 500 && e.status !== 502 && e.status !== 504
    ? "Something went wrong on the app server. Try again; if it keeps happening, check the backend terminal."
    : "Couldn't reach the app server. Check that it's running, then try again.";
}

export type Messages = Record<string, string>;

export interface FavoriteView {
  items: string[];
  charts: string[];
}

export const api = {
  messages: () => call<{ messages: Messages; screen_names: Record<string, string>; min_n: number; line_max_items: number; max_charts: number }>("/messages"),
  demoToday: () => call<{ demo_mode: boolean; today: string }>("/demo/today"),
  setDemoToday: (date: string) => call<{ today: string }>("/demo/today", { method: "POST", body: JSON.stringify({ date }) }),
  teams: () => call<Team[]>("/teams"),
  state: (t: string) => call<TeamState>(`/teams/${t}/state`),
  results: (t: string) => call<Results>(`/teams/${t}/results`),
  scores: (t: string) => call<Scores>(`/teams/${t}/scores`),
  history: (t: string) => call<History>(`/teams/${t}/history`),
  action: (t: string, action: string, body: Record<string, unknown> = {}) =>
    call<ActionResult>(`/teams/${t}/actions/${action}`, { method: "POST", body: JSON.stringify(body) }),
  chat: (t: string, message: string, active_screen: string) =>
    call<ChatReply>(`/teams/${t}/chat`, {
      method: "POST",
      body: JSON.stringify({ message, active_screen }),
    }),
  // Favorite view per team (SPEC 6.4, task 03 A5); save and reset only after the manager confirms
  view: (t: string) => call<{ favorite: FavoriteView | null }>(`/teams/${t}/view`),
  saveView: (t: string, v: FavoriteView) => call<{ favorite: FavoriteView }>(`/teams/${t}/view`, { method: "PUT", body: JSON.stringify(v) }),
  resetView: (t: string) => call<{ favorite: null }>(`/teams/${t}/view`, { method: "DELETE" }),
  // team member list (task 03 A9): owner select and "Edit team list"; names never go to a model
  members: (t: string) => call<{ members: Member[] }>(`/teams/${t}/members`),
  saveMembers: (t: string, names: string[]) =>
    call<{ members: Member[]; message: string | null }>(`/teams/${t}/members`, { method: "PUT", body: JSON.stringify({ names }) }),
  extractNotes: (t: string, filename: string, data_base64: string) =>
    call<{ text: string | null; message: string | null }>(`/teams/${t}/notes/extract`, {
      method: "POST",
      body: JSON.stringify({ filename, data_base64 }),
    }),
  chatHistory: (t: string) => call<{ role: "user" | "assistant"; text: string }[]>(`/teams/${t}/chat`),
};

/** One chat answer (task 04). `ai` = model text that passed the output check ("AI-generated"); fixed messages are not.
 *  `button` is a SCREENS key for one "Go to" link; `sources` are built by the back end (SPEC 6.2). */
export type ChatSource = { kind: "data" | "gallup" | "history"; label: string; screen?: string; excerpt?: string };
// `table`: rows the model asked for with show_table, built by code from tool results (labelled columns, display
// rounding); null otherwise. The UI only draws it.
export type ChatTable = Record<string, string | number | null>[];
export type ChatReply = { reply: string; ai: boolean; button: string | null; sources: ChatSource[]; table?: ChatTable | null };

export const SCREENS: Record<string, { href: string; name: string }> = {
  "1": { href: "/results", name: "Read the results" },
  "2": { href: "/kit", name: "Plan the meeting" },
  "3": { href: "/meeting", name: "Record what was agreed" },
  "4": { href: "/review", name: "Review and decide" },
  overview: { href: "/overview", name: "Survey overview" },
  history: { href: "/history", name: "Decision History" },
  scores: { href: "/scores", name: "Score record" },
  track: { href: "/track", name: "Track actions" },
  metrics: { href: "/", name: "Dashboard" },
};
