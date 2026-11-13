"""GW Azure OpenAI client (instructor's access guide; overrides SPEC 10 where they differ).

- Resource gw-sb-07 only. Key from GW_AZURE_OPENAI_KEY only; never logged, printed or returned.
- Responses API, api_version 2025-03-01-preview, max_output_tokens 1600, reasoning effort minimal.
- Empty output -> wait and retry once. 429 -> backoff (max 2 retries), then RATE_LIMITED (the GW quota or rate is
  used up for now; OPEN_ITEMS #69). 5xx -> one retry.
- Content filter -> CONTENT_FILTERED. Missing key or deployment -> MODEL_UNAVAILABLE. Never crash.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

import config

T = TypeVar("T", bound=BaseModel)


@dataclass
class LLMResult:
    ok: bool
    output: BaseModel | None = None
    raw: str | None = None
    error: str | None = None  # MODEL_UNAVAILABLE | RATE_LIMITED | CONTENT_FILTERED | INVALID_OUTPUT | AUTH_ERROR | DEPLOYMENT_NOT_FOUND
    latency_ms: int = 0
    deployment: str = ""
    tokens_in: int = 0  # from response.usage; read by the LLM judge (Evaluation v5.1, 4.6)
    tokens_out: int = 0


class LLM(Protocol):
    deployment: str

    def structured(self, *, instructions: str, input: str | list, schema: type[T]) -> LLMResult: ...


class AzureLLM:
    def __init__(self, deployment: str | None = None):
        from openai import AzureOpenAI

        self.deployment = deployment or config.AZURE_OPENAI_DEPLOYMENT_CHAT
        self._client = AzureOpenAI(
            azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
            api_key=config.api_key(),
            api_version=config.AZURE_OPENAI_API_VERSION,
            timeout=30,  # SPEC 10
        )

    def _request(self, send: Callable[[], object], empty: Callable[[object], bool]) -> tuple[object | None, str | None]:
        """One model call with the SPEC 10 retries. (response, None) or (None | last response, error)."""
        import openai

        attempts_429 = attempts_5xx = attempts_empty = 0
        while True:
            try:
                response = send()
            except openai.RateLimitError:
                if attempts_429 >= 2:
                    return None, "RATE_LIMITED"
                attempts_429 += 1
                time.sleep(2 ** attempts_429)
                continue
            except openai.InternalServerError:
                if attempts_5xx >= 1:
                    return None, "MODEL_UNAVAILABLE"
                attempts_5xx += 1
                continue
            except openai.BadRequestError as exc:
                code = (getattr(exc, "code", "") or "") + str(getattr(exc, "body", ""))
                return None, "CONTENT_FILTERED" if "content_filter" in code else "MODEL_UNAVAILABLE"
            except (openai.AuthenticationError, openai.PermissionDeniedError):
                # 401/403: stop and tell the human (the instructor wants these reported)
                return None, "AUTH_ERROR"
            except openai.NotFoundError:
                return None, "DEPLOYMENT_NOT_FOUND"
            except (openai.APIConnectionError, openai.APITimeoutError):
                return None, "MODEL_UNAVAILABLE"
            except ValidationError:
                return None, "INVALID_OUTPUT"

            details = getattr(response, "incomplete_details", None)
            if details is not None and getattr(details, "reason", None) == "content_filter":
                return None, "CONTENT_FILTERED"
            if empty(response):
                if attempts_empty >= 1:
                    return response, "INVALID_OUTPUT"
                attempts_empty += 1
                time.sleep(1)
                continue
            return response, None

    def structured(self, *, instructions: str, input: str | list, schema: type[T]) -> LLMResult:
        start = time.monotonic()
        response, error = self._request(lambda: self._client.responses.parse(
            model=self.deployment, instructions=instructions, input=input, text_format=schema,
            max_output_tokens=config.MAX_OUTPUT_TOKENS, reasoning={"effort": config.REASONING_EFFORT},
        ), lambda r: getattr(r, "output_parsed", None) is None)
        if error:
            return self._fail(error, start, raw=getattr(response, "output_text", None))
        usage = getattr(response, "usage", None)
        return LLMResult(True, response.output_parsed, response.output_text, latency_ms=_ms(start),
                         deployment=self.deployment, tokens_in=getattr(usage, "input_tokens", 0) or 0,
                         tokens_out=getattr(usage, "output_tokens", 0) or 0)

    def _fail(self, error: str, start: float, raw: str | None = None) -> LLMResult:
        return LLMResult(False, error=error, raw=raw, latency_ms=_ms(start), deployment=self.deployment)


@dataclass
class FakeLLM:
    """Canned JSON per schema name, for tests and offline demos. Never touches the network.

    `responses` maps a schema class name to a JSON string, a list of JSON strings (one per
    call, to exercise retry/fallback), or a callable(input) -> JSON string.
    """

    responses: dict[str, str | list[str] | Callable[[str | list], str]] = field(default_factory=dict)
    deployment: str = "fake"
    calls: list[tuple[str, str | list]] = field(default_factory=list)
    def structured(self, *, instructions: str, input: str | list, schema: type[T]) -> LLMResult:
        self.calls.append((schema.__name__, input))
        canned = self.responses.get(schema.__name__)
        if canned is None:
            return LLMResult(False, error="MODEL_UNAVAILABLE", deployment=self.deployment)
        if isinstance(canned, list):
            raw = canned.pop(0) if canned else None
            if raw is None:
                return LLMResult(False, error="MODEL_UNAVAILABLE", deployment=self.deployment)
        elif callable(canned):
            raw = canned(input)
        else:
            raw = canned
        try:
            return LLMResult(True, schema.model_validate(json.loads(raw)), raw, deployment=self.deployment)
        except (ValidationError, json.JSONDecodeError):
            return LLMResult(False, raw=raw, error="INVALID_OUTPUT", deployment=self.deployment)


def _ms(start: float) -> int:
    return int((time.monotonic() - start) * 1000)


_llm: LLM | None = None


def get_llm() -> LLM | None:
    """The app's model, or None when no key is set (every mode then uses its fallback)."""
    global _llm
    if _llm is not None:
        return _llm
    if config.LLM_MODE == "fake":
        from llm.fake_responses import demo_fake_llm

        _llm = demo_fake_llm()
    elif config.api_key() and config.endpoint_is_ours():  # another endpoint: every mode uses its fallback
        _llm = AzureLLM()
    return _llm


def set_llm(llm: LLM | None) -> None:
    """Tests inject a FakeLLM here."""
    global _llm
    _llm = llm
