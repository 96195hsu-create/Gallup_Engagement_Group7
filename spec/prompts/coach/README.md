# spec/prompts/coach/

Conversation Coach prompts. The diagram of where every prompt runs is in `../README.md`.

| file | used where → what it writes |
| --- | --- |
| `generate_kit.md` | Step 2, **Create the kit** / **Regenerate** → the meeting kit |
| `form_themes.md` | Step 4, **Group into themes** → themes over the team's anonymous questions (SPEC 15.2) |
| `adjust_kit.md` | Chat hand-off, **change the kit** ("make it shorter", "add a question on X") → a new kit draft on step 2 (SPEC 15.3) |
