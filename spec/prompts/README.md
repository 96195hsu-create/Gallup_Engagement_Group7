# spec/prompts/

What the AI is told, one file per job (`<agent>/<mode>.md`). The first line is `version:`; raise it when you change
the text. Everything below that line is sent to the model as written, so notes for people go here, not in the file.
`shared_rules.md` is sent before every prompt. The team owns `shared_rules.md` and every "Must not" section.

## Where each prompt is used

![Where each prompt runs](../../docs/diagrams/prompt-map.svg)

Every prompt but `action_names` is in use. When the model is unavailable, the step shows a template instead.

| prompt | used where | what it writes | status |
| --- | --- | --- | --- |
| `shared_rules.md` | before every prompt below | rules for all AI text; must contain `{{CANARY}}` | in use |
| `orchestrator/chat.md` | Ask (chat): every message | the answer; every number from a tool, checked before it is shown | in use (task 04) |
| `results_analysis/card_rationales.md` | Step 1, after **Set goal** | "why" text on each of the three cards | in use |
| `coach/generate_kit.md` | Step 2, **Create the kit** / **Regenerate** | the meeting kit (agenda, questions) | in use |
| `coach/adjust_kit.md` | Ask (chat), such as *make it 20 minutes* | a new kit draft | in use |
| `coach/form_themes.md` | Step 4, **Group by topic (AI)** | the team's questions grouped into themes | in use |
| `plan_followup/invite_message.md` | Step 3, **Draft the invitation** | the invitation, without survey numbers | in use |
| `plan_followup/extract_notes.md` | Step 5, **Organize notes** | draft commitments from the meeting notes | in use |
| `plan_followup/action_names.md` | no button in the final version; the back end action `suggest_action_names` still works | two short names for each commitment | not on screen |
| `plan_followup/plan_check_text.md` | Step 5, **Explain these and suggest what to do** | the plan check's warnings in plain words | in use |
| `plan_followup/assistant.md` | Ask (chat) on steps 6 and 7 | options for a stuck commitment, the review or a team update | in use |
| `plan_followup/action_ideas.md` | Step 5, **Find action ideas from Gallup** | ideas for the focus items, each citing one Gallup passage | in use (2026-11-16) |
| `plan_followup/review_summary.md` | Step 7, **Draft review summary** | draft summary for the record | in use |

In the step screens, numbers never appear in a prompt's output as digits: the AI writes placeholders like
`{{Q02.mean}}` and the app fills in the real value. In chat, the AI writes real numbers, but only ones a tool gave it;
the chat check compares every number with the tool results and shows a fixed message if they don't match.

| folder | agent |
| --- | --- |
| `orchestrator/` | Orchestrator: answers in chat |
| `results_analysis/` | Results Analysis Agent: card texts |
| `coach/` | Conversation Coach: meeting kit, themes of the team's questions |
| `plan_followup/` | Plan & Follow-up Agent: invitation, notes, action ideas and names, plan check, assistant, review summary |
