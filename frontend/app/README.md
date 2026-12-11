# frontend/app/

Screens. Each folder is one URL and holds a single `page.tsx`. Screen designs: `spec/design/screens/`; rules: `spec/ui_reference.md`.

| file | what it is |
| --- | --- |
| `layout.tsx` | Page frame shared by every screen (sidebar, top bar, assistant) |
| `globals.css` | Design tokens: colours, type, spacing |
| `page.tsx` | `/` Home dashboard |
| `results/` | `/results` Step 1: read the results |
| `kit/` | `/kit` Step 2: plan the meeting |
| `invite/` | `/invite` Step 3 (optional): invite the team |
| `input/` | `/input` Step 4 (optional): gather the team's anonymous questions |
| `about/` | `/about` About this app: who sees what, what is simulated, data limits, how the effect is tracked |
| `metrics/` | `/metrics` Is the app working? Product success measures across teams (demo presenter only) |
| `check/` | `/check?team=…` The team check at the review: each member answers two questions from 1 to 5, anonymously (no sidebar) |
| `login/` | `/login` Sign in with a demo account; a manager sees only their own team (no sidebar) |
| `form/` | `/form?team=…` The team's anonymous pre-meeting form (what team members see; no sidebar) |
| `meeting/` | `/meeting` Step 5: record what was agreed |
| `summary/` | `/summary` The current cycle on one printable page: goal, items, commitments and status, review answers |
| `done/` | `/done?cycle=…` A finished cycle: what was promised and done, what the team said, every cycle so far, the next step |
| `track/` | `/track` Step 6: track actions |
| `review/` | `/review` Step 7: review and decide |
| `overview/` | `/overview` Survey overview |
| `scores/` | `/scores` Score record |
| `history/` | `/history` Decision history |
| `favicon.ico` | Browser tab icon |
