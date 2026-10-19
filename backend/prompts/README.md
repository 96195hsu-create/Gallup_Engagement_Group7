# backend/prompts/

Prompt text, one folder per agent and one file per mode (`<agent>/<mode>.md`). Each file starts with `version:`. The team owns `shared_rules.md` and every "Must not" section.

| file | what it is |
| --- | --- |
| `shared_rules.md` | Rules sent before every prompt; must contain `{{CANARY}}` (team-owned) |
| `orchestrator/` | Chat classification |
| `results_analysis/` | Card rationales, explain a card |
| `coach/` | Meeting kit, Gallup Q&A |
| `plan_followup/` | Meeting notes, review summary |
| `interface/` | Screen actions |
