"""Canned FakeLLM behaviour for offline demos (LLM_MODE=fake). Clearly not a real model: chat looks up an item named
in the message with get_item and states two of its numbers; step modes have no canned output (they use fallbacks)."""

from __future__ import annotations

import json
import re
from decimal import ROUND_HALF_UP, Decimal

from llm.client import FakeLLM

PREFIX = "[Offline demo answer]"


def _chat(input: list, allow_tools: bool) -> dict:
    outputs = [i for i in input if isinstance(i, dict) and i.get("type") == "function_call_output"]
    message = next(i["content"] for i in reversed(input) if isinstance(i, dict) and i.get("role") == "user")
    message = message.split("Manager's message:\n")[-1].lower()
    if outputs:
        row = json.loads(outputs[-1]["output"])
        if row.get("mean") is None:
            return {"text": f"{PREFIX} There is no reportable result for that item."}
        mean = Decimal(repr(row["mean"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return {"text": f"{PREFIX} In {row['year']}, {row['item_id']} {row['short_name']} has a mean of {mean} and a "
                        f"percentile of {row['percentile']} (Synthetic Benchmark)."}
    item = re.search(r"\bq(0\d|1[0-2])\b", message)
    if "why" in message:
        return {"text": f"{PREFIX} Survey scores don't tell us why they changed. Your team is the best source for that."}
    if item and allow_tools:
        return {"tool_calls": [{"name": "get_item", "arguments": {"item_id": f"Q{item.group(1)}"}}]}
    return {"text": f"{PREFIX} I can help you read this team's results, prepare the team conversation and follow up "
                    f"on commitments."}


def demo_fake_llm() -> FakeLLM:
    return FakeLLM(chat_steps=_chat, deployment="fake-offline-demo")
