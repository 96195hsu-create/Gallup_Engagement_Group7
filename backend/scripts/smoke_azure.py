"""One tiny Responses API call to check the GW Azure connection. Prints only `ok` or `failed: <reason>`.

Usage: uv run python scripts/smoke_azure.py
A 401/403 means: stop and tell the instructor (unexpected access behaviour must be reported).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import BaseModel  # noqa: E402

import config  # noqa: E402


class Pong(BaseModel):
    reply: str


def main() -> int:
    if not config.api_key():
        print("failed: GW_AZURE_OPENAI_KEY is not set (.env or shell)")
        return 1
    from llm.client import AzureLLM

    result = AzureLLM().structured(instructions="Reply with OK.", input="ping", schema=Pong)
    print("ok" if result.ok else f"failed: {result.error}")
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
