# frontend/components/

UI pieces used by several screens.

| file | what it is |
| --- | --- |
| `BusyScreen.tsx` | While the AI writes the kit or a regenerated part: a layer over the whole app, the rest inert |
| `Checkin.tsx` | "Meet with the team" on steps 6 and 7: plan the check-in (day, time, how often), invite from the manager's email with a calendar file |
| `ComeBack.tsx` | Ways back to the cycle: what waits (Home chips, the sidebar count), the count in the tab title, and "Remind me" (one event for the manager's own calendar) |
| `Feedback.tsx` | Good / Fine / Bad on AI output (chat answers, cards, kit, meeting draft, review summary); saved by the back end, changes nothing on the page |
| `ShareLink.tsx` | The team's form or team check link with a message ready to paste into Teams, Slack or email (steps 4 and 7); nothing is sent |
| `GoalPicker.tsx` | Step 1 business goal list: each metric's change from last year as a better / worse chip, the suggested one tagged, metrics with no data grey |
| `GoalPath.tsx` | Business goal → Q12 items (with their scores) → team actions in one line, on the cycle summary; numbers from the back end |
| `ui.tsx` | Design-system parts: `Page`, `PageHeader`, `TaskCard`, `ActionBar`, `Button`, `Fold`, `Panel`, `Note`, chips and pills |
| `Shell.tsx` | Page frame: sidebar, top bar, reading column, assistant drawer |
| `Sidebar.tsx` | Steps 1–7 in four phases, plus Home and the record pages |
| `TeamScore.tsx` | A team answer at the review: the score out of 5 on a five-part bar, or the word of an older review |
| `TopBar.tsx` | Team picker, page context and the assistant button |
| `AssistantDrawer.tsx` | Chat with the assistant, opened from the top bar |
| `AiMonitor.tsx` | On `/metrics`: the AI now (status, alerts, calls) and what becomes of AI suggestions, read again every 30 seconds |
| `charts.tsx` | Small inline SVG charts of backend-formatted values |
| `TrendLines.tsx` | Up to 5 lines on one chart (items or need levels), legend on top, details below on hover |
| `ScoreHeatmap.tsx` | Selected items by survey year, each cell coloured by its score; pointing at a cell shows details below |
| `DateField.tsx` | Date input that always shows English |
| `useAction.tsx` | Runs a SPEC 5.2 button action and shows feedback next to it |
| `flow.tsx` | Step rules on screen: `useStep`, the preview of a locked step, the read-only and editing banners, the unsaved-edits guard (`lib/flow.ts`) |
| `previews.tsx` | Example content for each step while it is locked |
| `Brand.tsx` | The EnvolAI mark and name |
| `RouteMap.tsx` | Line icons for each kind of part, and the anchor the last part of a step scrolls to |
| `CycleName.tsx` | The cycle's name on each step's header row, with Rename (user 2026-11-24) |
| `CycleSwitcher.tsx` | Several active cycles (SPEC 15.1): the list on Home with Start another cycle, and the sidebar switcher |
| `ManageCycle.tsx` | Finish, close or delete the current cycle, and the note after one closes |
| `QuestionList.tsx` | The meeting's question list in the meeting: mark asked with a note (step 5); step 2 ticks and orders on the kit's own cards |
| `linked.tsx` | "This cycle's items" strip under a page title (step 7) |
