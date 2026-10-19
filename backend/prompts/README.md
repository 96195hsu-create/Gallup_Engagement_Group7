# backend/prompts/

What the AI is told, one file per job (`<agent>/<mode>.md`). The first line is `version:`; raise it when you change
the text. Everything below that line is sent to the model as written, so notes for people go here, not in the file.
`shared_rules.md` is sent before every prompt. The team owns `shared_rules.md` and every "Must not" section.

## Where each prompt is used

```mermaid
flowchart TB
    subgraph STEPS["Buttons on the steps"]
        direction LR
        subgraph S1["Step 1 · Results"]
            direction TB
            b1(["Set goal"]) --> cr["results_analysis/<br/>card_rationales"]
        end
        subgraph S2["Step 2 · Plan"]
            direction TB
            b2(["Create the kit"]) --> gk["coach/<br/>generate_kit"]
        end
        subgraph S5["Step 5 · Record"]
            direction TB
            b5(["Organize notes"]) --> en["plan_followup/<br/>extract_notes"]
        end
        subgraph S7["Step 7 · Review"]
            direction TB
            b7(["Draft review summary"]) --> rs["plan_followup/<br/>review_summary"]
        end
        S1 ~~~ S2 ~~~ S5 ~~~ S7
    end
    subgraph AS["Ask the assistant"]
        direction LR
        m(["a chat message,<br/>any screen"]) --> cl["orchestrator/<br/>classify"]
        cl -->|"about a Q12 item"| ec["results_analysis/<br/>explain_card"]
        cl -->|"about Gallup"| gq["coach/<br/>gallup_qa"]
        cl -->|"go to a screen"| sa["interface/<br/>screen_action"]
    end
    STEPS ~~~ AS

    classDef built fill:#E8F5EE,stroke:#2E7D57,stroke-width:1.5px,color:#14301F
    classDef later fill:#F4F5F7,stroke:#9AA3AF,stroke-dasharray:4 3,color:#4B5563
    classDef btn fill:#FFFFFF,stroke:#C9D1DB,color:#1F2933
    class cr,ec,cl built
    class gk,en,rs,gq,sa later
    class b1,b2,b5,b7,m btn
    style STEPS fill:#FFFFFF,stroke:#E3E7EC
    style S1 fill:#FAFBFC,stroke:#D5DAE1
    style S2 fill:#FAFBFC,stroke:#D5DAE1
    style S5 fill:#FAFBFC,stroke:#D5DAE1
    style S7 fill:#FAFBFC,stroke:#D5DAE1
    style AS fill:#F7F8FF,stroke:#C3C8F0
```

Green: in use now. Grey dashed: written later (Demo 0 shows a fixed fallback text there).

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
