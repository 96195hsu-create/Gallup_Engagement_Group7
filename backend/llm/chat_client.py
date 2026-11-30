"""Chat model client with function calling (SPEC 10, task 04 section 8).

The step-screen modes use the shared ModeCall (structured JSON). The chat needs tool calls, so it uses this small
interface instead:

    ChatLLM.respond(instructions=..., items=[...], tools=[...]) -> LLMTurn(text, tool_calls)

`items` are Responses API input items (messages, function_call, function_call_output), so the Azure adapter passes
them through unchanged. Tests use `FakeChatLLM`; they never call the real API.

Security (AGENTS / SPEC 10): resource gw-sb-07 only; the key comes only from the environment variable
GW_AZURE_OPENAI_KEY and is never logged, stored or returned.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

RESOURCE = "gw-sb-07"  # Group 7 only; the endpoint URL itself lives only in config (SPEC 13.3 #27)
API_VERSION = "2025-03-01-preview"
DEPLOYMENT = "gpt-5.4"
MAX_OUTPUT_TOKENS = 1600  # SPEC 10: never lower it


class ModelUnavailable(Exception):
    """No key, the model cannot be reached, or retries are used up -> MODEL_UNAVAILABLE."""


class RateLimited(ModelUnavailable):
    """429 after the retries: the GW quota or rate is used up for now -> RATE_LIMITED (OPEN_ITEMS #69)."""


class ContentFiltered(Exception):
    """Azure content filter -> CONTENT_FILTERED."""


@dataclass
class ToolCall:
    call_id: str
    name: str
    arguments: dict[str, Any]
    raw_arguments: str = ""


@dataclass
class LLMTurn:
    text: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    tokens_in: int = 0
    tokens_out: int = 0


class ChatLLM(Protocol):
    def respond(self, *, instructions: str, items: list[dict], tools: list[dict]) -> LLMTurn: ...


def _setting(name: str, default: Any) -> Any:
    try:
        import config  # host settings (SPEC 2.4), if present
        return getattr(config, name, default)
    except ImportError:
        return default


class AzureChatLLM:
    """GW Azure OpenAI (gw-sb-07) through the Responses API with function calling."""

    def __init__(self) -> None:
        key = os.environ.get("GW_AZURE_OPENAI_KEY")
        if not key:
            raise ModelUnavailable("no key")
        from openai import AzureOpenAI  # imported lazily so tests and fallbacks work without the package

        import config

        endpoint = config.AZURE_OPENAI_ENDPOINT
        if not config.endpoint_is_ours(endpoint):  # full hostname checked; never another group's resource (SPEC 10)
            raise ModelUnavailable("endpoint is not Group 7's resource")
        self._client = AzureOpenAI(azure_endpoint=endpoint, api_key=key,
                                   api_version=_setting("AZURE_OPENAI_API_VERSION", API_VERSION),
                                   # SPEC 10: 30 s, and only the retries below. The SDK's own retries came on top and
                                   # one answer took 74 s (2026-11-30)
                                   timeout=30, max_retries=0)
        self._deployment = _setting("AZURE_OPENAI_DEPLOYMENT_CHAT", DEPLOYMENT)
        # SPEC 10 says "minimal", but gpt-5.4 on gw-sb-07 rejected it in the 2026-10-14 live test; the app keeps the
        # configured effort until the team decides (spec/OPEN_ITEMS.md #4).
        self._effort = _setting("REASONING_EFFORT", "minimal")

    def respond(self, *, instructions: str, items: list[dict], tools: list[dict]) -> LLMTurn:
        import openai

        kwargs: dict[str, Any] = dict(model=self._deployment, instructions=instructions, input=items,
                                      max_output_tokens=MAX_OUTPUT_TOKENS, reasoning={"effort": self._effort})
        if tools:
            kwargs["tools"] = tools
        rate_retries, server_retries, empty_retries = 2, 1, 1
        while True:
            try:
                response = self._client.responses.create(**kwargs)
            except openai.RateLimitError as e:
                if rate_retries == 0:
                    raise RateLimited("rate limit")
                rate_retries -= 1
                time.sleep(_wait(e, 2 ** (2 - rate_retries)))
                continue
            except openai.BadRequestError as e:
                if "content_filter" in str(getattr(e, "code", "")) or "content_filter" in str(e):
                    raise ContentFiltered() from None
                raise ModelUnavailable("bad request") from None
            except openai.APIStatusError as e:
                if getattr(e, "status_code", 500) >= 500 and server_retries:
                    server_retries -= 1
                    continue
                raise ModelUnavailable("api error") from None
            except openai.APIConnectionError:  # a timeout too: one more try, as for a server error
                if server_retries:
                    server_retries -= 1
                    continue
                raise ModelUnavailable("connection") from None
            details = getattr(response, "incomplete_details", None)
            if getattr(details, "reason", None) == "content_filter":
                raise ContentFiltered()
            turn = _parse(response)
            if turn.text or turn.tool_calls:
                return turn
            if empty_retries == 0:
                raise ModelUnavailable("empty output")
            empty_retries -= 1
            time.sleep(1)


MAX_WAIT_S = 15  # the longest pause before one retry


def _wait(error: Any, default: float) -> float:
    """The pause the service asks for (Retry-After), at most MAX_WAIT_S; otherwise the back-off."""
    headers = getattr(getattr(error, "response", None), "headers", None) or {}
    try:
        return min(float(headers.get("retry-after")), MAX_WAIT_S)
    except (TypeError, ValueError):
        return default


def _parse(response: Any) -> LLMTurn:
    calls = []
    for item in getattr(response, "output", []) or []:
        if getattr(item, "type", None) == "function_call":
            raw = getattr(item, "arguments", "") or "{}"
            try:
                args = json.loads(raw)
            except json.JSONDecodeError:
                args = {"__invalid_json__": raw}
            calls.append(ToolCall(call_id=getattr(item, "call_id", ""), name=getattr(item, "name", ""),
                                  arguments=args if isinstance(args, dict) else {}, raw_arguments=raw))
    usage = getattr(response, "usage", None)
    return LLMTurn(text=(getattr(response, "output_text", "") or "").strip() or None, tool_calls=calls,
                   tokens_in=getattr(usage, "input_tokens", 0) or 0, tokens_out=getattr(usage, "output_tokens", 0) or 0)


class FakeChatLLM:
    """Scripted model for tests. Each script step is a str (final answer), a list of (name, args) tool calls, or an
    Exception instance to raise. Every request is recorded in `.requests`."""

    def __init__(self, script: list[Any]):
        self.script = list(script)
        self.requests: list[dict] = []

    def respond(self, *, instructions: str, items: list[dict], tools: list[dict]) -> LLMTurn:
        self.requests.append({"instructions": instructions, "items": json.loads(json.dumps(items, default=str)),
                              "tools": [t.get("name") for t in tools]})
        if not self.script:
            raise ModelUnavailable("script exhausted")
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        if isinstance(step, str):
            return LLMTurn(text=step)
        n = len(self.requests)
        return LLMTurn(text=None, tool_calls=[ToolCall(call_id=f"c{n}_{i}", name=name, arguments=dict(args),
                                                       raw_arguments=json.dumps(args))
                                              for i, (name, args) in enumerate(step)])
