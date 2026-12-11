# spec/tasks/

One file per task. A task starts with "Read AGENTS.md, then do spec/tasks/<file>". Read `00_READ_FIRST.md` before any
task file. Paths in these files are from the team's layout (`docs/SPEC.md`, `Dataset/`, `data/build_app_db.py`, ...);
AGENTS.md maps them to this repository.

**All tasks here are done** (December 2026). The files are kept as written, so they still describe work as to do.

| file | what it is |
| --- | --- |
| `00_READ_FIRST.md` | Read first (2026-10-22): which files are current, and the old text that is void |
| `03_ALIGN_WITH_HANDBOOK.md` | Task 3 (done): align the web app with SPEC v1.7. Part A = small changes now (A1–A14); Part B = the real back end, one phase per PR |
| `04_CHAT_ASSISTANT.md` | Task 4 (done): the chat assistant (Orchestrator, 8 data tools, Text-to-SQL sandbox, output check) |
| `06_INTEGRATE_AGENT_HANDOFFS.md` | Task 6 (done 2026-10-27): merge the RAG, Results Analysis, Conversation Coach and Plan & Follow-up handoffs; the `_handoff/` package it names was kept outside the repo. Results: `docs/log/PROGRESS.md`, `spec/OPEN_ITEMS.md` #52–59 |
| `07_STRICT_FLOW.md` | Task 7 (done 2026-10-30): previews, read-only steps, Edit and what follows from it |
| `TEMPLATE.md` | Copy it to start a new task: what changes, documents first, tests first, done when |

Tasks 01 (UI mockup) and 02 (Demo 0 build) were deleted on 2026-10-22; their valid content is in SPEC v1.7.
