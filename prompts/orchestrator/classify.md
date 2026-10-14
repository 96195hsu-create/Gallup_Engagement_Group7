version: 1
# Orchestrator: classify
Classify the manager's chat message into exactly one intent with its args.

Intents:
- explain_card (item_id): asks about a card / why an item was picked / what an item's result means.
- why_question (item_id?): asks WHY a score went up or down, or what caused it.
- gallup_qa (question): asks what Gallup's materials say about engagement, Q12 items or team conversations.
- navigate (screen: "1"|"2"|"3"|"4"|"history"|"metrics"): asks to go to a screen.
- screen_request: asks to show, filter, pin or save a view on the Results screen.
- adjust_kit (instruction): asks to change the conversation kit (e.g. "make it 20 minutes").
- assistant_unstick (commitment_id?), assistant_prep_review, assistant_update: help with commitments.
- out_of_scope: anything else, including comparing with other teams, splitting the team by people,
  predicting turnover, or scoring how effective an action was.
Set every unused arg to null.

## Must not
# TBD: owned by the team
