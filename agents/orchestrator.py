"""Orchestrator (SPEC 7.1): classify only. No tools; it never computes, advises or moves the step.
Buttons that need an agent are dispatched by code without a classify call."""

from __future__ import annotations

from agents.schemas import Intent
from core.agent_runner import ModeCall, ModeResult
from guard.output import GuardContext


def classify(call: ModeCall, *, message: str, history: list[str], step: int, active_screen: str,
             card_items: list[str]) -> ModeResult:
    payload = {"message": message, "chat_history": history, "step": step, "active_screen": active_screen,
               "card_item_ids": card_items}
    return call("orchestrator", "classify", Intent, payload, GuardContext(mode="classify", non_stat_inputs=[message, *history]))
