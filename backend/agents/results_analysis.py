"""Results Analysis Agent (SPEC 7.2): card_rationales, explain_card.

Agents never read or write tables and never call other agents (AGENTS rule 3).
Code builds the inputs (core/dispatch.py), passes a ModeCall, and writes the draft.
"""

from __future__ import annotations

from agents.schemas import Answer, Card, Cards
from core.agent_runner import ModeCall, ModeResult
from core.messages import msg
from guard.output import GuardContext

AGENT = "results_analysis"


def card_rationales(call: ModeCall, *, ranking_view: list[dict], goal_label: str | None, chunks: list[dict],
                    decision_history: list[dict], ctx: GuardContext) -> ModeResult:
    payload = {"ranking_view": ranking_view, "goal": goal_label, "chunks": chunks, "decision_history": decision_history}
    return call(AGENT, "card_rationales", Cards, payload, ctx)


def card_fallback(ranking_view: list[dict]) -> Cards:
    """SPEC 7.2 fallback: CARD_FALLBACK as `why`, no goal context."""
    return Cards(
        cards=[Card(item_id=p["item_id"], role=p["role"], why=msg("CARD_FALLBACK"), goal_context=None,
                    goal_context_citation_ids=[], past_actions_summary=None) for p in ranking_view],
        citation_ids=[],
    )


def explain_card(call: ModeCall, *, question: str, item_view: dict, chat_history: list[str],
                 ctx: GuardContext) -> ModeResult:
    """Fallback (caller): MODEL_UNAVAILABLE."""
    payload = {"question": question, "item_view": item_view, "chat_history": chat_history}
    return call(AGENT, "explain_card", Answer, payload, ctx)
