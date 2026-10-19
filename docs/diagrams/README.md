# docs/diagrams/

Every picture in the docs. Each `.mmd` file is the Mermaid source; the `.svg` next to it is drawn from it by
beautiful-mermaid (`cd frontend && npm run diagrams`). Never edit an `.svg` by hand. CI fails when an `.svg` does not
match its `.mmd`. Colours: green = you / in use, blue = coding agent / the model, amber = team / records, grey = other.

| file | picture | shown in |
| --- | --- | --- |
| `ai-answer.mmd`, `ai-answer.svg` | how one AI answer is put together: system prompt, input, RAG, model, checks | `README.md` |
| `workflow.mmd`, `workflow.svg` | how a change gets into the app | `WORKFLOW.md` |
| `which-document.mmd`, `which-document.svg` | which file in `spec/` to change | `WORKFLOW.md`, `spec/README.md` |
| `docs-map.mmd`, `docs-map.svg` | what each folder in `docs/` holds | `docs/README.md` |
| `data-flow.mmd`, `data-flow.svg` | raw data → cleaned layer → `data/app.db` | `docs/ARCHITECTURE.md` |
| `request-flow.mmd`, `request-flow.svg` | how a button click or chat message moves through the app | `docs/ARCHITECTURE.md` |
| `prompt-map.mmd`, `prompt-map.svg` | which button or chat message runs each prompt | `spec/prompts/README.md` |
