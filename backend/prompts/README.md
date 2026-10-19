# backend/prompts/

What the AI is told, one file per job (`<agent>/<mode>.md`). The first line is `version:`; raise it when you change
the text. Everything below that line is sent to the model as written, so notes for people go here, not in the file.
`shared_rules.md` is sent before every prompt. The team owns `shared_rules.md` and every "Must not" section.

## Where each prompt is used

![Where each prompt runs](../../docs/diagrams/prompt-map.svg)

Green: in use now. Grey: written later (Demo 0 shows a fixed fallback text there).

| prompt | used where | what it writes | status |
| --- | --- | --- | --- |
| `shared_rules.md` | before every prompt below | rules for all AI text; must contain `{{CANARY}}` | team-owned |
| `orchestrator/classify.md` | Ask the assistant: every message | which kind of question it is (never an answer) | in use |
| `results_analysis/card_rationales.md` | Step 1, after **Set goal** | "why" text on each of the three cards | in use |
| `results_analysis/explain_card.md` | Ask the assistant: a question about a Q12 item | the chat answer about that item | in use |
| `coach/generate_kit.md` | Step 2, **Create the kit** / **Regenerate** | the meeting kit (agenda, questions) | later (P5) |
| `coach/gallup_qa.md` | Ask the assistant: a question about Gallup | an answer from the four Gallup PDFs | later (P5) |
| `plan_followup/extract_notes.md` | Step 5, **Organize notes** | draft commitments from the meeting notes | later (P5) |
| `plan_followup/review_summary.md` | Step 7, **Draft review summary** | draft summary for the record | later (P5) |
| `interface/screen_action.md` | Ask the assistant: "go to…", "open…" | which screen to open | not in Demo 0 |

Numbers never appear in a prompt's output as digits: the AI writes placeholders like `{{Q02.mean}}` and the app fills
in the real value. A prompt that asks the AI for a number will fail the output check and show the fallback.

| folder | agent |
| --- | --- |
| `orchestrator/` | Orchestrator: sorts chat messages |
| `results_analysis/` | Results Analysis Agent: card texts, item explanations |
| `coach/` | Conversation Coach: meeting kit, Gallup questions |
| `plan_followup/` | Plan & Follow-up Agent: notes, review summary |
| `interface/` | Interface Agent: screen requests |
