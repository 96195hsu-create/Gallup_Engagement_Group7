# frontend/app/

Screens. Each folder is one URL and holds a single `page.tsx`. Screen designs: `docs/design/screens/`; rules: `docs/reference/ui_reference.md`.

| file | what it is |
| --- | --- |
| `layout.tsx` | Page frame shared by every screen (sidebar, top bar, assistant) |
| `globals.css` | Design tokens: colours, type, spacing |
| `page.tsx` | `/` Home dashboard |
| `results/` | `/results` Step 1: read the results |
| `kit/` | `/kit` Step 2: plan the meeting |
| `meeting/` | `/meeting` Step 5: record what was agreed |
| `track/` | `/track` Step 6: track actions |
| `review/` | `/review` Step 7: review and decide |
| `overview/` | `/overview` Survey overview |
| `scores/` | `/scores` Score record |
| `history/` | `/history` Decision history |
| `favicon.ico` | Browser tab icon |
