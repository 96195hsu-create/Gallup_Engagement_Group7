# frontend/components/

UI pieces used by several screens.

| file | what it is |
| --- | --- |
| `Feedback.tsx` | Good / Fine / Bad on AI output (chat answers, cards, kit, meeting draft, review summary); saved by the back end, changes nothing on the page |
| `ui.tsx` | Design-system parts: `Page`, `PageHeader`, `TaskCard`, `ActionBar`, `Button`, `Fold`, `Panel`, `Note`, chips and pills |
| `Shell.tsx` | Page frame: sidebar, top bar, reading column, assistant drawer |
| `Sidebar.tsx` | Steps 1–7 in four phases, plus Home and the record pages |
| `TopBar.tsx` | Team picker, page context and the assistant button |
| `AssistantDrawer.tsx` | Chat with the assistant, opened from the top bar |
| `charts.tsx` | Small inline SVG charts of backend-formatted values |
| `TrendLines.tsx` | Up to 5 lines on one chart (items or need levels), legend on top, details below on hover |
| `ScoreHeatmap.tsx` | Selected items by survey year, each cell coloured by its score; pointing at a cell shows details below |
| `linked.tsx` | "Linked Q12 items" strip under a page title |
| `DateField.tsx` | Date input that always shows English |
| `useAction.tsx` | Runs a SPEC 5.2 button action and shows feedback next to it |
| `flow.tsx` | Step rules on screen: `useStep`, the preview of a locked step, the read-only and editing banners, the unsaved-edits guard (`lib/flow.ts`) |
| `previews.tsx` | Example content for each step while it is locked |
| `Brand.tsx` | The EnvolAI mark and name |
| `RouteMap.tsx` | The route map under a step's title (parts: done, now, to do, optional) and the icons for each kind of part |
| `ManageCycle.tsx` | Finish, close or delete the current cycle, and the note after one closes |
