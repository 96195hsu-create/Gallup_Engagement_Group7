# spec/

**Everything the team edits is in this folder, and nothing else is.** These files say what the app should do; a coding
agent turns every change here into tests and code (see `WORKFLOW.md`). Explanations and records are in `docs/`.
Where the system prompt, RAG, SQL and the model live: [README.md, "Where is …?"](../README.md#where-is-).

![Which document to change](../docs/diagrams/which-document.svg)

| file | what it decides | where it shows up |
| --- | --- | --- |
| `SPEC/` | the rules: steps, numbers, rankings, fixed messages, privacy; one file per section, its README is the index | the whole app |
| `ui_reference.md` | how every screen looks and reads | every screen |
| `design/` | every screen as an image and a clickable canvas | every screen |
| `cleaned_layer_v1.0.md` | how the raw survey data is cleaned and totalled | the numbers on every screen |
| `OPEN_ITEMS.md` | decisions taken, default values (`# TBD`) and what is still open | thresholds, defaults |
| `prompts/` | what the AI is told for each job; its README shows which button runs each prompt | AI text on cards, kit, chat |
| `word_lists/` | blocked words and injection patterns | every text box and chat message |
| `tasks/` | one file per change for the coding agent; start from `TEMPLATE.md` | — |
