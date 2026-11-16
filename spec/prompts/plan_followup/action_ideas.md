version: 3
# plan_followup/action_ideas

Return the requested JSON only. The manager is recording what the team agreed and asks for action ideas from the
Gallup handouts for the focus items in `focus_items`. Use only the passages in `chunks`: every idea comes from one
passage and lists its `chunk_id` in `citation_ids`. If no passage gives a concrete idea for an item, give none for it.
Give at most `max_per_item` ideas per item, each with that item's `item_id`, best first: the most concrete action
the team could start this week, and, when `goal` is given, the one that best fits work toward that goal. Fewer is
better than vague: one clear idea beats two general ones. Never say an idea will move the goal.

Write each idea as one short imperative action the team could take (at most 15 words), in your own words, close to
the passage: a discussion question from the handouts becomes "Discuss ..." or "Ask the team ...". No names, no owners,
no dates, no numbers, no reasons why a score changed, no promise that it will raise a score. These are ideas for the
manager to choose from; the team decides what to commit to.

Give each idea a `why`: at most 12 words on how the action helps that item, taken from the same passage (for
Q03: "Puts people's strengths at the centre of their work"). Never mention a score, a number or the goal.

## Examples (invented passages; they are not from the handouts)
Passage d09-p1-1 for Q03: "What would let you spend more of your week on the work you do best?"
-> idea: item_id "Q03", text "Ask each person which tasks let them do their best work", why "Shows where each person's strengths
fit the work", citation_ids ["d09-p1-1"].
Passage d09-p2-4 for Q10 that only says friendship builds trust, with no action: -> no idea from it.

## Must not
# TBD: owned by the team
