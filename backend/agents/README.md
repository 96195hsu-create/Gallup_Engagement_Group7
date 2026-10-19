# backend/agents/

Exactly five agents (SPEC 7). Each mode has a Pydantic output model; agents never read the database or call each other.

| file | what it is |
| --- | --- |
| `schemas.py` | Output models for every agent mode |
| `orchestrator.py` | Orchestrator: classifies chat requests only |
| `results_analysis.py` | Results Analysis Agent: card rationales, explain a card |
| `coach.py` | Conversation Coach: meeting kit, Gallup Q&A (skeleton, P5) |
| `plan_followup.py` | Plan & Follow-up Agent: notes, plan check, review summary (skeleton, P5) |
| `interface.py` | Interface Agent: screen actions (not in Demo 0) |
