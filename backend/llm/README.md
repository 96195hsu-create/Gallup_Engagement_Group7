# backend/llm/

Talking to the model. `LLM_MODE=fake` (tests, CI) never calls Azure.

| file | what it is |
| --- | --- |
| `client.py` | GW Azure OpenAI Responses API client (structured output for step modes, function calling for chat) with retries and fallbacks; `FakeLLM`; `get_llm` / `set_llm` |
| `fake_responses.py` | Canned FakeLLM chat for offline demos (`LLM_MODE=fake`) |
| `prompt_loader.py` | Loads `spec/prompts/shared_rules.md` + `spec/prompts/<agent>/<mode>.md` and fills the canary |
| `chat_client.py` | The chat model client (Orchestrator handoff): Azure Responses API with function calling, Group 7's resource only, key from the environment; `FakeChatLLM` for tests |
