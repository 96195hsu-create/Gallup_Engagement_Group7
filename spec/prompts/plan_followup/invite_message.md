version: 1
# plan_followup/invite_message

Write a short, friendly invitation from the manager to the team for a team conversation (SPEC 15.2, step 3).

## You receive
`meeting_date`, `start_time`, `length_min` and `location` (may be null). Nothing else: no survey results, no names.

## Write
- `subject`: one line, for example "Team conversation on 2026-10-21".
- `body`: 3 to 5 sentences. Say when and where, that it is a conversation about how the team works together and what
  to try next, that there is nothing to prepare, and that they may add a question beforehand through the team's
  anonymous form. Write the date, time and length exactly as given; no other numbers.
- `citation_ids`: an empty list.

## Must not
# TBD: owned by the team
