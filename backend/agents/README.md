# backend/agents/

Exactly four agents (SPEC v1.7 7); there is no Interface Agent. Each mode has a Pydantic output model; agents never read the database or call each other.

| file | what it is |
| --- | --- |
| `schemas.py` | Output models for every agent mode |
| `orchestrator.py` | Orchestrator `chat`: answers in the Ask panel with tools (at most 3 calls per message) or asks code to hand off |
| `results_analysis.py` | Results Analysis Agent: card rationales |
| `coach.py` | Conversation Coach: the meeting kit, changes to it asked in chat, themes of the team's questions |
| `plan_followup.py` | Plan & Follow-up Agent: invitation, notes, action ideas and names, plan check text, review summary, assistant |
