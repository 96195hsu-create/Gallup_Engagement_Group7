# frontend/lib/

Non-visual helpers.

| file | what it is |
| --- | --- |
| `answers.ts` | Reads the review's two answers as stored, the 1-to-5 ones and the older words |
| `api.ts` | Typed client for every backend endpoint |
| `useData.ts` | Fetches team data and refetches after an action |
| `presenter.ts` | Whether the demo presenter is signed in (only they see "Add sample answers") |
| `team.tsx` | The selected team (kept in this browser) |
| `local.ts` | Per-browser drafts and conveniences, never records |
| `format.ts` | Display helpers for already-formatted values |
| `roles.ts` | This cycle's three items and their role (strength or opportunity), for colouring them the same on every page |
| `flow.ts` | The rules for moving between the seven steps: when each opens, when it becomes read-only, and its Edit button |
