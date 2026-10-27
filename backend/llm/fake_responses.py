"""Canned behaviour for offline demos (LLM_MODE=fake). Clearly not a real model.

- Chat (`OfflineDemoChat`, used by core/chat_service.py): looks up an item named in the message with get_item and
  states two of its numbers; a "why" question gets the reference wording of SPEC 6.1.
- Step modes (`demo_fake_llm`): no canned output, so they use their fallbacks.
"""

from __future__ import annotations

import json
import re
from decimal import ROUND_HALF_UP, Decimal

from llm.chat_client import LLMTurn, ToolCall
from llm.client import FakeLLM

PREFIX = "[Offline demo answer]"


class OfflineDemoChat:
    """A ChatLLM (llm/chat_client.py) for the offline demo."""

    def respond(self, *, instructions: str, items: list[dict], tools: list[dict]) -> LLMTurn:
        outputs = [i for i in items if i.get("type") == "function_call_output"]
        message = next((i["content"] for i in reversed(items) if i.get("role") == "user"), "").lower()
        if outputs:
            row = json.loads(outputs[-1]["output"])
            if not row.get("available", True) or row.get("mean") is None:
                return LLMTurn(text=f"{PREFIX} There is no reportable result for that item.")
            mean = Decimal(str(row["mean"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            return LLMTurn(text=f"{PREFIX} In {row['year']}, {row['item_id']} has a mean of {mean} and a percentile "
                                f"of {row['percentile']} on the Synthetic Benchmark.")
        if "why" in message:
            return LLMTurn(text=f"{PREFIX} Survey scores don't tell us why they changed. Your team is the best source "
                                f"for that.")
        item = re.search(r"\bq(0\d|1[0-2])\b", message)
        if item and tools:
            args = {"item_id": f"Q{item.group(1)}"}
            return LLMTurn(text=None, tool_calls=[ToolCall("demo_1", "get_item", args, json.dumps(args))])
        return LLMTurn(text=f"{PREFIX} I can help you read this team's results, prepare the team conversation and "
                            f"follow up on commitments.")


def demo_fake_llm() -> FakeLLM:
    return FakeLLM(deployment="fake-offline-demo")
