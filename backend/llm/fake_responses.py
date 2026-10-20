"""Canned FakeLLM behaviour for offline demos (LLM_MODE=fake). Clearly not a real model:
classification is keyword-based and answers are fixed sentences that pass the output guard."""

from __future__ import annotations

import json
import re

from llm.client import FakeLLM


def _intent(user_input) -> str:
    payload = json.loads(user_input.split("\n\nYour previous answer")[0]) if isinstance(user_input, str) else {}
    message = payload.get("message", "").lower()
    item = re.search(r"\bq(0\d|1[0-2])\b", message)
    item_id = f"Q{item.group(1)}" if item else None
    args = {"item_id": item_id, "instruction": None, "commitment_id": None, "question": None, "screen": None}
    if "why" in message:
        intent = "why_question"
    elif any(w in message for w in ("show", "pin", "filter", "trend", "over the years", "chart")):
        intent = "screen_request"
    elif item_id:
        intent = "explain_card"
    elif "go to" in message or "open" in message:
        intent = "navigate"
        for word, screen in (("result", "1"), ("kit", "2"), ("meeting", "3"), ("review", "4"), ("history", "history")):
            if word in message:
                args["screen"] = screen
    else:
        intent = "out_of_scope"
    return json.dumps({"intent": intent, "args": args})


def _answer(user_input) -> str:
    payload = json.loads(user_input.split("\n\nYour previous answer")[0])
    view = payload["item_view"]
    i = view["item_id"]
    text = (f"[Offline demo answer] {i} has a mean of {{{{{i}.mean}}}} and a percentile of {{{{{i}.percentile}}}} "
            f"(Synthetic Benchmark).")
    if view.get("combined"):
        text += f" Its combined rank is {view['combined']}, from its mean rank {view['r_mean']} and percentile rank {view['r_pct']}."
    return json.dumps({"text": text, "citation_ids": []})


def demo_fake_llm() -> FakeLLM:
    return FakeLLM(responses={"Intent": _intent, "Answer": _answer}, deployment="fake-offline-demo")
