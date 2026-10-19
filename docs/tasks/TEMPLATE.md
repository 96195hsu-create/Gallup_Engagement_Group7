# Task: <short name>

Copy this file to `docs/tasks/NN_<name>.md`, fill it in, then tell your coding agent:
"Read AGENTS.md, then do docs/tasks/NN_<name>.md".

## What changes (what a manager will see or get)

<one or two sentences>

## Documents updated first

- [ ] <SPEC.md section, docs/reference/ui_reference.md section, a prompt, a word list … or "none">

## Tests that prove it (written before the code; they fail until it is done)

- [ ] <test file and what it checks; for a screen-only change: "screen check by eye at /<page>">

## Done when

- [ ] the tests above pass
- [ ] "Check before release" is green (VS Code task, or `cd backend && uv run pytest -q` and `cd frontend && npm run check`)
