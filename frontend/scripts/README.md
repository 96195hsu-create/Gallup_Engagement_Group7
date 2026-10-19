# frontend/scripts/

Build helpers run with npm from `frontend/`.

| file | what it is |
| --- | --- |
| `render-diagrams.mjs` | Draws every `docs/diagrams/*.mmd` as an `.svg` next to it with beautiful-mermaid (`npm run diagrams`); `npm run diagrams:check` fails when an SVG is out of date (CI runs it) |
