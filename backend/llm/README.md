# backend/llm/

Talking to the model. `LLM_MODE=fake` (tests, CI) never calls Azure.

| file | what it is |
| --- | --- |
| `client.py` | GW Azure OpenAI Responses API client with retries and fallbacks; `get_llm` / `set_llm` |
| `fake_responses.py` | Canned FakeLLM answers for offline demos and tests |
| `prompt_loader.py` | Loads `spec/prompts/shared_rules.md` + `spec/prompts/<agent>/<mode>.md` and fills the canary |
