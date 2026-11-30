# spec/prompts/plan_followup/

Plan & Follow-up Agent prompts. The diagram of where every prompt runs is in `../README.md`.

| file | used where → what it writes |
| --- | --- |
| `invite_message.md` | Step 3, **Draft the invitation** → invitation subject and text (SPEC 15.2) |
| `extract_notes.md` | Step 5, **Organize notes** → draft commitments |
| `action_ideas.md` | Step 5, **Find action ideas from Gallup** → ideas for the focus items, each from one Gallup passage (manager adds the ones the team agreed) |
| `action_names.md` | Step 5, **Suggest names** → 2 short names for each commitment, so the manager chooses one instead of writing it |
| `review_summary.md` | Step 7, **Draft review summary** → draft summary |
| `plan_check_text.md` | Step 5, **Explain these warnings** → a short explanation and one suggestion per plan-check flag (SPEC 15.3) |
| `assistant.md` | Chat hand-off on steps 6 and 7 (stuck commitment, review prep, team update) → an answer and options for the team (SPEC 15.3) |
