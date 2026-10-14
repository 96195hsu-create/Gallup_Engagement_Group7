"""Pydantic output models for every agent mode (SPEC 7).

Fields typed `Prose` are free text written by the model; the prose rules of the output
guard (SPEC 9.2 rules 2 and 5-10) apply only to them. Every top-level model has
`citation_ids`.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel

PROSE = "prose"
Prose = Annotated[str, PROSE]
# Output models have no defaults: strict structured output requires every field.

ItemId = Literal["Q00", "Q01", "Q02", "Q03", "Q04", "Q05", "Q06", "Q07", "Q08", "Q09", "Q10", "Q11", "Q12"]


# ---------------------------------------------------------------- 7.1 Orchestrator
Intents = Literal[
    "explain_card", "screen_request", "adjust_kit", "why_question", "assistant_unstick",
    "assistant_prep_review", "assistant_update", "gallup_qa", "navigate", "out_of_scope",
]


class IntentArgs(BaseModel):
    item_id: str | None
    instruction: str | None
    commitment_id: int | None
    question: str | None
    screen: str | None  # "1" | "2" | "3" | "4" | "history" | "metrics"


class Intent(BaseModel):
    intent: Intents
    args: IntentArgs


# ---------------------------------------------------------------- 7.2 Results Analysis
class Card(BaseModel):
    item_id: ItemId
    role: Literal["strength", "opportunity"]
    why: Prose
    goal_context: Prose | None
    goal_context_citation_ids: list[str]
    past_actions_summary: Prose | None


class Cards(BaseModel):
    cards: list[Card]
    citation_ids: list[str]


class Answer(BaseModel):
    text: Prose
    citation_ids: list[str]


# ---------------------------------------------------------------- 7.3 Conversation Coach
class AgendaItem(BaseModel):
    title: Prose
    minutes: int
    purpose: Prose


class KitQuestion(BaseModel):
    item_id: ItemId | None
    text: str  # prose only when source == "project" (handled by the guard)
    source: Literal["gallup", "project"]
    citation_ids: list[str]


class Guidance(BaseModel):
    text: str  # prose only when kind == "summary"
    kind: Literal["quote", "summary"]
    citation_ids: list[str]


class Kit(BaseModel):
    goal_framing: Prose | None
    goal_framing_citation_ids: list[str]
    agenda: list[AgendaItem]
    self_reflection: list[KitQuestion]
    questions_to_explore: list[KitQuestion]
    guidance: list[Guidance]
    citation_ids: list[str]


class QA(BaseModel):
    answer: Prose
    citation_ids: list[str]
    found: bool


# ---------------------------------------------------------------- 7.4 Plan & Follow-up
class Reason(BaseModel):
    quote: str  # exact substring of the notes


class CommitmentDraft(BaseModel):
    text: str
    owner_name: str
    due_date: date | None


class MeetingDraft(BaseModel):
    reasons: list[Reason]
    chosen_items: list[ItemId]
    commitments: list[CommitmentDraft]
    citation_ids: list[str]


class PlanCheckText(BaseModel):
    message: Prose
    suggestions: list[Prose]
    citation_ids: list[str]


class ReviewSummary(BaseModel):
    text: Prose
    citation_ids: list[str]


class AssistantReply(BaseModel):
    text: Prose
    options_for_team: list[Prose]
    citation_ids: list[str]


# ---------------------------------------------------------------- 7.5 Interface
class ScreenAction(BaseModel):
    action: Literal["show_view", "set_level_filter", "pin", "unpin", "save_team_default",
                    "reset_to_system_default", "unsupported"]
    view: Literal["cross_period_trends", "need_levels", "response_distribution", "goal_kpi_trend"] | None
    item: ItemId | None
    level: Literal["all", "basic", "individual", "teamwork", "growth"] | None
    citation_ids: list[str]
