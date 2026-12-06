// Typed client for the FastAPI backend (proxied at /api by next.config.ts).
// Every number arrives pre-formatted by the backend; the UI never computes statistics.

export type Band = "High" | "Middle" | "Low" | null;

export interface Team {
  team_id: string;
  team_name: string;
  department_name: string;
  department_type: string;
}

export interface CheckinView {
  planned: { meeting_date: string; start_time: string; length_min: number; place: string; repeats: string; planned_on: string; subject: string; body: string } | null;
  defaults: { meeting_date: string; start_time: string; length_min: number; place: string; repeats: string };
  lengths: number[];
  review_date: string | null;
}

export interface Attention { kind: string; tone: "late" | "today" | "soon" | "idle"; text: string; screen: number; count: number }

export interface TeamState {
  team: Team & { headcount: number; manager_name: string };
  demo_today: string;
  // invite_sent_on / form_opened_on: optional steps 3 and 4 (SPEC 15.2), null until done
  // stage: the flow rules' one scale (lib/flow.ts); reopened_from: the stage Cancel returns to while a record is edited
  // label: the cycle's name (the manager's, or built from its month and focus items or goal; core/cycle_names.py)
  cycle: { cycle_id: number; cycle_number: number; label: string; name: string | null; step: number; stage: number; reopened_from: number | null; next_review_date: string | null; invite_sent_on?: string | null; form_opened_on?: string | null };
  // what waits for the manager now, most urgent first (backend core/attention.py)
  attention: Attention[];
  stale: { screen: number; text: string }[]; // work an earlier change has overtaken (SPEC 3.2 needs_review)
  // SPEC 15.1: every active cycle (the selected one is `cycle`), at most max_active_cycles
  cycles: { cycle_id: number; cycle_number: number; label: string; stage: number; selected: boolean; focus_items: string[]; next_review_date: string | null }[];
  max_active_cycles: number;
  last_closed: { cycle_number: number; closed_on: string; label: string } | null; // the latest cycle that ended (a deleted one never shows)
  goal: { metric_id: string; label: string; baseline: string | null; baseline_period: string | null; set_on: string } | null;
  survey: { survey_id: string; n: number; eligible: number };
  new_survey_notice: string | null;
  next_value: string | null; // "Next value: 2027 survey" (SPEC v1.7 6.4 NEXT_VALUE)
  // all eight KPIs; `available` false = grey in the goal selector with `note` (KPI_NOT_AVAILABLE)
  metrics: { metric_id: string; label: string; better: string; available: boolean; note: string | null; change: string | null; verdict: string | null; suggested: boolean }[];
  // step 1 default: the KPI that got worse the most (code rule), pre-selected until a goal is set
  suggested_goal?: { metric_id: string; reason: string } | null;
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
  cards_notice?: string | null; // why the card explanations are the template (usage limit or AI unavailable)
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
    name: string | null;
    label: string;
    step: number;
    status: string;
    close_reason: string | null;
    started_on: string;
    closed_on: string | null;
    next_review_date: string | null;
    goals: { metric_id: string; label: string; set_on: string; replaced_on: string | null }[];
    records: { record_id: number; kind: string; version: number; confirmed_on: string }[];
    meeting?: { meeting_date?: string; focus_items?: string[]; key_points?: string[]; quotes?: { text: string }[]; first_review_date?: string; questions?: { text: string; source: string; asked: boolean }[] } | null;
    commitments?: { commitment_id: number; item_id: string; text: string; due_date: string | null; progress: string; status: string; answers_quote: string | null; tracked: string; at_close?: string; updated_on?: string; can_update?: boolean }[]; // at_close: as the cycle ended; tracked: now (backend core/later_updates.py)
    tracked_as?: "live" | "at_review";
    review?: { held_date?: string; answer_did_we_do_it?: string; answer_did_it_help?: string; summary_text?: string; evidence?: unknown; statuses?: Record<string, string>; agreed?: string[] } | null;
    decision?: { choice?: string } | null;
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
export interface Commitment { commitment_id: number; item_id: string; text: string; name?: string | null; done_when?: string | null; due_date: string | null; progress: "not_started" | "in_progress" | "done"; status: "not_started" | "in_progress" | "done"; owner?: string | null; overdue?: boolean }
// Step 2 kit draft (task 06): the Kit fields plus code-added parts. `sources` labels "Gallup" questions and guidance.
export interface KitQuestion { item_id: string | null; text: string; source: "gallup" | "project"; citation_ids: string[] }
export type LastTimeRow = Record<string, string | number | null> & { follow_up?: { text: string; source: "model" | "template" } };
// the meeting's question list: kit questions, last time's follow-ups and the team's chosen form questions
export interface QuestionRow { text: string; source: "team" | "follow_up" | "ai"; item_id: string | null; ask: boolean; asked: boolean; note: string }
export interface KitData {
  question_list?: QuestionRow[];
  draft: {
    goal_framing: string | null; goal_framing_citation_ids: string[];
    agenda: { title: string; minutes: number; purpose: string; kind?: "open" | "discuss" | "reflect" | "plan" }[];
    self_reflection: KitQuestion[]; questions_to_explore: KitQuestion[];
    guidance: { text: string; kind: "quote" | "summary"; citation_ids: string[] }[]; citation_ids: string[];
    ticked_items: string[]; minutes: number;
    sources: { chunk_id: string; doc: string; title: string; page_or_section: number | string }[];
    // follow_up: the question for the team on that row, an AI draft ("model") or the template
    last_time: LastTimeRow[];
    carryovers: { commitment_id: number; text: string; item_id: string; due_date: string | null; progress: string; status: string }[];
    questions_from_team: string[]; model_error: string | null; source: string; needs_review: boolean;
    kit_source?: string; // set when the manager added the team's questions: the source of the kit itself
  } | null;
  cycle_items: { item_id: string; short_name: string; role: "strength" | "opportunity" }[];
  minutes_options: number[];
  default_minutes: number;
}

export interface MeetingData { question_list?: QuestionRow[]; draft: { meeting_date?: string; notes?: string; first_review_date?: string | null; first_review_date_is_suggestion?: boolean; first_review_date_source?: "manager" | "notes" | "default" | null; first_review_date_manual?: boolean; first_review_date_ai_suggestion?: boolean; focus_items?: string[]; commitments?: { item_id: string | null; text: string; name?: string | null; done_when?: string | null; owner_member_id?: number | null; due_date?: string | null; is_suggestion?: boolean; ai_suggestion?: boolean; due_date_is_suggestion?: boolean; due_date_ai_suggestion?: boolean; commitment_id?: number; carried_over?: boolean; cycle_id?: number }[]; extraction?: { key_points: string[]; quotes: { text: string }[]; suggestions: string[]; possible_names?: string[] } } | null; cycle_items: { item_id: string; short_name: string }[]; members: Member[]; next_review_date: string | null;
  // step 5, Find action ideas from Gallup: options in each Action field, never commitments by themselves
  plan_check_text?: { message: string; suggestions: string[] } | null;
  action_ideas?: { focus_items: string[]; ideas: { item_id: string; text: string; why?: string; source: { title: string; page: number } | null }[]; model_error?: string | null } | null;
  action_names?: { names: Record<string, string[]>; model_error?: string | null } | null }
// Optional steps 3 and 4 (SPEC 15.2). Step 3 goes out from the manager's own email app; no calendar is read
export interface InviteText { subject: string; body: string }
export interface InviteData {
  draft: (InviteText & { meeting_date: string; start_time: string; length_min: number; location: string; source: string }) | null;
  sent: { meeting_date: string; start_time: string; length_min: number; location: string; message: InviteText; sent_on: string; replies: { accepted: number; maybe: number; declined: number; no_reply: number; recorded?: boolean; reminded_on?: string } } | null;
  length_options: number[];
  defaults: { meeting_date: string | null; start_time: string; length_min: number; location: string };
  headcount: number;
}
export interface FormOption { item_id: string; short_name: string; text: string }
export interface InputData {
  form: { opened_on: string; closes_at: string; open: boolean; response_count: number; reminder_on: string } | null;
  options: FormOption[];
  min_n: number;
  shown: boolean;
  hidden_message: string | null;
  votes: Record<string, number> | null;
  questions: string[] | null;
  themes: { themes: { title: string; item_id?: string | null; question_indexes: number[] }[]; source: string } | null;
  kit_questions: string[];
  kit_exists: boolean;
}
export interface TeamCheck { team_name: string; open: boolean; commitments: { commitment_id: number; item_id: string | null; text: string }[] }
export interface TeamCheckView { opened_on: string; open: boolean; closed_on: string | null; response_count: number; min_n: number; shown: boolean; scores: Record<string, { mean: string; n: number }> }
export interface TeamForm { team_name: string; open: boolean; closes_at: string | null; options: FormOption[]; max_questions: number; min_n: number }

export interface Carryover { carryover_id: number; choice: "bring" | "close_with_reason" | "decide_later"; reason: string | null; commitment_id: number; item_id: string; text: string; progress: string; status: string; due_date: string | null; from_cycle: number; from_label: string }

export interface TrackData { commitments: Commitment[]; reminders: { kind: string; recipient: string; scheduled_on: string; text: string }[]; next_review_date: string | null; focus_items: string[]; owner_reminders_on: boolean; monday_summary_on: boolean; summary_weekday?: number; status?: { overdue: number; message: string } }
export interface ReviewData { suggested_next?: { choice: "keep_going" | "adjust_plan" | "new_focus"; message: string } | null; draft: { held_date?: string; answer_did_we_do_it?: string; answer_did_it_help?: string; statuses?: Record<string, string>; agreed?: string[]; summary_text?: string } | null; confirmed: boolean; team_check?: TeamCheckView | null; commitments: Commitment[]; evidence: { kpi: { label: string; before: string; next_value: string; better?: "lower" | "higher"; year?: number | null; history?: { year: number; value: string; raw: string }[] } | null; items: string[]; note: string } }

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

/** What went wrong and what to do, in plain words; never a bare status code. */
export function errorText(e: unknown): string {
  const status = e instanceof ApiError ? e.status : 0;
  if (status === 401) return "Your sign-in has ended. Sign in again, then repeat the last step.";
  if (status === 403) return "This team isn't yours, so the app can't change it. Pick your own team at the top.";
  if (status === 404) return "That item no longer exists. Reload the page to see the current state.";
  if (status === 409 || status === 422) return "That change doesn't fit what's on the page now. Reload the page and try again.";
  if (status === 429) return "Too many requests in a short time. Wait a minute, then try again.";
  if (status >= 500 && status !== 502 && status !== 504) return "Something went wrong on the app server. Reload the page to check what was saved, then try again.";
  return "Couldn't reach the app server. Your changes on this page are kept; try again in a moment.";
}

export type Messages = Record<string, string>;

export interface Rate {
  numerator: number;
  denominator: number;
  rate: string | null;
}
/** Live AI monitoring and what becomes of AI suggestions (OPEN_ITEMS #110): counts only, for the demo presenter. */
export interface AiMonitor {
  checked_at: string;
  status: "ok" | "look" | "down" | "quiet";
  alerts: { level: "high" | "look"; key: string; text: string }[];
  calls: number;
  answered: number;
  caught: number;
  failed: number;
  answered_rate: string | null;
  slowest: string | null;
  ratings: { good: number; fine: number; bad: number };
  agents: { name: string; calls: number; answered: number; caught: number; failed: number; errors: string[] }[];
}
export interface AiReliance {
  parts: { name: string; kept: number; edited: number; removed: number; total: number; kept_rate: string | null }[];
  kept: Rate;
  untouched: Rate;
  user_tests: number;
}
export interface ProductKpis {
  label: string;
  window: { from: string; to: string };
  conversation_days: number;
  conversation_rate: Rate;
  shared_ownership_rate: Rate;
  review_completion_rate: Rate;
}

export interface FavoriteView {
  items: string[];
  charts: string[];
}

export const api = {
  messages: () => call<{ messages: Messages; screen_names: Record<string, string>; min_n: number; line_max_items: number; max_charts: number }>("/messages"),
  demoToday: () => call<{ demo_mode: boolean; today: string }>("/demo/today"),
  setDemoToday: (date: string) => call<{ today: string }>("/demo/today", { method: "POST", body: JSON.stringify({ date }) }),
  teams: () => call<Team[]>("/teams"),
  // sign-in (judges' feedback): demo accounts, no passwords; the server keeps a signed session cookie
  accounts: () => call<{ account_id: string; name: string }[]>("/accounts"),
  login: (account_id: string) => call<{ ok: boolean }>("/login", { method: "POST", body: JSON.stringify({ account_id }) }),
  logout: () => call<{ ok: boolean }>("/logout", { method: "POST" }),
  me: () => call<{ signed_in: boolean; login_required: boolean; account: { account_id: string; name: string } | null }>("/me"),
  state: (t: string) => call<TeamState>(`/teams/${t}/state`),
  // SPEC 15.3 Metrics page (demo presenter only): counts across teams, no team names
  metrics: () => call<ProductKpis>("/metrics"),
  monitor: (days: number) => call<{ health: AiMonitor; reliance: AiReliance }>(`/monitor?days=${days}`),
  results: (t: string) => call<Results>(`/teams/${t}/results`),
  scores: (t: string) => call<Scores>(`/teams/${t}/scores`),
  history: (t: string) => call<History>(`/teams/${t}/history`),
  kit: (t: string) => call<KitData>(`/teams/${t}/kit`),
  invite: (t: string, date?: string, time?: string) =>
    call<InviteData>(`/teams/${t}/invite${date && time ? `?date=${encodeURIComponent(date)}&start_time=${encodeURIComponent(time)}` : ""}`),
  input: (t: string) => call<InputData>(`/teams/${t}/input`),
  carryovers: (t: string) => call<{ carryovers: Carryover[]; editable: boolean }>(`/teams/${t}/carryovers`),
  form: (t: string, cycle?: string | null) => call<TeamForm>(`/teams/${t}/form${cycle ? `?cycle=${cycle}` : ""}`),
  // the team check at the review: what a team member sees, and one anonymous answer
  check: (t: string, cycle?: string | null) => call<TeamCheck>(`/teams/${t}/check${cycle ? `?cycle=${cycle}` : ""}`),
  // the plan as a short message for Teams or Slack (the calendar file is a plain link: /api/teams/{t}/calendar.ics)
  planMessage: (t: string) => call<{ text: string }>(`/teams/${t}/plan-message`),
  // words in the notes that may point to one person, before they go to the model (nothing is saved)
  notesPointers: (t: string, notes: string) =>
    call<{ pointers: string[] }>(`/teams/${t}/notes/pointers`, { method: "POST", body: JSON.stringify({ notes }) }),
  answerCheck: (t: string, answers: Record<string, string>, cycle?: string | null) =>
    call<{ ok: boolean; message: string | null }>(`/teams/${t}/check${cycle ? `?cycle=${cycle}` : ""}`, { method: "POST", body: JSON.stringify({ answers }) }),
  answerForm: (t: string, vote: string | null, questions: string[], cycle?: string | null) =>
    call<{ ok: boolean; message: string | null }>(`/teams/${t}/form${cycle ? `?cycle=${cycle}` : ""}`, { method: "POST", body: JSON.stringify({ vote, questions }) }),
  meeting: (t: string) => call<MeetingData>(`/teams/${t}/meeting`),
  track: (t: string) => call<TrackData>(`/teams/${t}/track`),
  checkin: (t: string) => call<CheckinView>(`/teams/${t}/checkin`),
  review: (t: string) => call<ReviewData>(`/teams/${t}/review`),
  // the manager's Good / Fine / Bad on AI output (backend core/feedback.py); changes nothing else
  feedback: (t: string, body: { kind: string; rating: 1 | 0 | -1; ref_id?: number; note?: string }) =>
    call<{ ok: boolean; message: string | null }>(`/teams/${t}/feedback`, { method: "POST", body: JSON.stringify(body) }),
  // the plan check of step 5's rows as edited (#78); computed by the back end, nothing is saved
  planCheck: (t: string, body: Record<string, unknown>) =>
    call<{ count: number; manager_count: number; warnings: { code: string; message: string; key: string | null }[]; by_review?: string | null }>(
      `/teams/${t}/plan-check`,
      { method: "POST", body: JSON.stringify(body) },
    ),
  action: (t: string, action: string, body: Record<string, unknown> = {}) =>
    call<ActionResult>(`/teams/${t}/actions/${action}`, { method: "POST", body: JSON.stringify(body) }),
  // page + thread: the conversation the message belongs to (one per cycle, page and thread; user 2026-11-24)
  chat: (t: string, message: string, active_screen: string, page?: string, thread?: number) =>
    call<ChatReply>(`/teams/${t}/chat`, {
      method: "POST",
      body: JSON.stringify({ message, active_screen, page, thread }),
    }),
  // Favorite view per team (SPEC 6.4, task 03 A5); save and reset only after the manager confirms
  view: (t: string) => call<{ favorite: FavoriteView | null }>(`/teams/${t}/view`),
  saveView: (t: string, v: FavoriteView) => call<{ favorite: FavoriteView }>(`/teams/${t}/view`, { method: "PUT", body: JSON.stringify(v) }),
  resetView: (t: string) => call<{ favorite: null }>(`/teams/${t}/view`, { method: "DELETE" }),
  // team member list (task 03 A9): owner select and "Edit team list"; names never go to a model
  members: (t: string) => call<{ members: Member[] }>(`/teams/${t}/members`),
  selectCycle: (t: string, cycleId: number) => call<{ ok: boolean }>(`/teams/${t}/cycles/${cycleId}/select`, { method: "POST" }),
  renameCycle: (t: string, cycleId: number, name: string) =>
    call<{ name: string | null; label: string }>(`/teams/${t}/cycles/${cycleId}/name`, { method: "PUT", body: JSON.stringify({ name }) }),
  saveMembers: (t: string, names: string[]) =>
    call<{ members: Member[]; message: string | null }>(`/teams/${t}/members`, { method: "PUT", body: JSON.stringify({ names }) }),
  extractNotes: (t: string, filename: string, data_base64: string) =>
    call<{ text: string | null; message: string | null }>(`/teams/${t}/notes/extract`, {
      method: "POST",
      body: JSON.stringify({ filename, data_base64 }),
    }),
  chatHistory: (t: string) =>
    call<{ turn_id: number; role: "user" | "assistant"; text: string; ts: string; cycle_id: number | null; page: string | null; thread: number | null }[]>(`/teams/${t}/chat`),
};

/** One chat answer (task 04). `ai` = model text that passed the output check ("AI-generated"); fixed messages are not.
 *  `button` is a SCREENS key for one "Go to" link; `sources` are built by the back end (SPEC 6.2). */
export type ChatSource = { kind: "data" | "gallup" | "history"; label: string; screen?: string; excerpt?: string };
// `table`: rows the model asked for with show_table, built by code from tool results (labelled columns, display
// rounding); null otherwise. The UI only draws it.
export type ChatTable = Record<string, string | number | null>[];
export type ChatReply = { reply: string; ai: boolean; turn_id?: number; button: string | null; sources: ChatSource[]; table?: ChatTable | null; follow_ups?: string[] };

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
