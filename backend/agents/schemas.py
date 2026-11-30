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


# ---------------------------------------------------------------- 7.2 Results Analysis
class Card(BaseModel):
    item_id: ItemId
    role: Literal["strength", "opportunity"]
    why: Prose
    goal_context: Prose | None
    goal_context_citation_ids: list[str]
    past_actions_summary: Prose | None


class RankingExplanation(BaseModel):
    text: Prose


class Cards(BaseModel):
    cards: list[Card]
    explanation: RankingExplanation | None  # None only in the code fallback (SPEC 7.2)
    citation_ids: list[str]


# ---------------------------------------------------------------- 7.3 Conversation Coach
class AgendaItem(BaseModel):
    title: Prose
    minutes: int
    purpose: Prose
    # what the part is for, shown as a small tag (user request 2026-11-17); the default reads a kit saved before it
    kind: Literal["open", "discuss", "reflect", "plan"] = "discuss"


class KitQuestion(BaseModel):
    item_id: ItemId | None
    text: str  # prose only when source == "project" (handled by the guard)
    source: Literal["gallup", "project"]
    citation_ids: list[str]


class Guidance(BaseModel):
    text: str  # prose only when kind == "summary"
    kind: Literal["quote", "summary"]
    citation_ids: list[str]


class ActionIdea(BaseModel):  # step 5: one idea from one Gallup passage for a focus item (2026-11-16)
    item_id: ItemId
    text: Prose
    citation_ids: list[str]
    why: Prose  # how the action helps this item, short (judges: make the path from goal to action explicit)


class ActionIdeas(BaseModel):
    ideas: list[ActionIdea]
    citation_ids: list[str]


class ActionName(BaseModel):  # step 5: short names for one commitment, best first (user request 2026-11-22)
    index: int
    options: list[Prose]


class ActionNames(BaseModel):
    names: list[ActionName]
    citation_ids: list[str]


class FollowUp(BaseModel):  # a question on one "Last time" row; `ref` is that row's index in the input
    ref: int
    text: Prose


class Kit(BaseModel):
    goal_framing: Prose | None
    goal_framing_citation_ids: list[str]
    agenda: list[AgendaItem]
    self_reflection: list[KitQuestion]
    questions_to_explore: list[KitQuestion]
    follow_ups: list[FollowUp]
    guidance: list[Guidance]
    citation_ids: list[str]


class FormTheme(BaseModel):  # SPEC 15.2 step 4
    title: Prose
    # the meeting topic the questions are about (one the team voted on), or None for a group of their own
    item_id: ItemId | None = None
    question_indexes: list[int]


class FormThemes(BaseModel):
    themes: list[FormTheme]
    citation_ids: list[str]


# ---------------------------------------------------------------- 7.4 Plan & Follow-up
class Quote(BaseModel):
    text: str  # exact substring of the replaced notes


class CommitmentDraft(BaseModel):
    text: str
    item_id: ItemId | None
    due_date: date | None
    due_date_is_suggestion: bool
    answers_quote: str | None
    is_suggestion: bool
    is_assigned_action: bool
    # an action plan (user request 2026-11-22): a short name, and "done when" only if the notes say it; the defaults
    # read a draft saved before them
    name: str | None = None
    done_when: str | None = None


class MeetingDraft(BaseModel):
    key_points: list[Prose]
    quotes: list[Quote]
    focus_items: list[ItemId]
    first_review_date: date | None
    first_review_date_is_suggestion: bool
    commitments: list[CommitmentDraft]
    suggestions: list[str]
    possible_names: list[str]
    citation_ids: list[str]


class Invite(BaseModel):  # SPEC 15.2 step 3
    subject: Prose
    body: Prose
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

