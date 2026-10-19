# backend/prompts/results_analysis/

Results Analysis Agent prompts. The diagram of where every prompt runs is in `../README.md`.

| file | used where → what it writes |
| --- | --- |
| `card_rationales.md` | Step 1, after **Set goal** → the "why" text on each card (in use) |
| `explain_card.md` | Ask the assistant, a question about a Q12 item → the answer (in use) |
