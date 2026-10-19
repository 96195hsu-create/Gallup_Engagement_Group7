> SPEC v1.3, section 0–1. Cut from the single SPEC.md and reworded in plain English on 2026-10-19; requirements, numbers, code names, headings and fixed messages unchanged. Index: [README.md](README.md).

# State of the Team Agent: Build Specification

Version 1.3 (2026-10-12). Owner: Group 7. Written to match "State of the Team Agent: Product Narrative and IAF Framework" (Oct 11, 2026).

## 0. How to read this spec

- This spec is the only document that says what to build. The team's framework and design docs explain *why*; they are kept outside the repo. If they disagree with this spec, this spec wins. Do not build anything that appears only in those docs.
- "must" and "must not" (also written MUST and MUST NOT) are hard requirements. "should" (SHOULD) is a strong default.
- TBD marks something the team has not decided yet. Do not invent a value for it. Use the stated default exactly, keep it in `config.py` (the settings file) as a named constant with a `# TBD` comment, and list it in the PR description.
- If something you need is not in this spec, stop and ask in the PR or issue. Do not guess.
- The reference implementation is Python 3.11 or later. Where a result depends on the programming language, as rounding does, Python's standard library decides what is correct.
- All text users see, all prompts, data labels and code comments are in English.

### 0.1 Glossary

| term | meaning |
| --- | --- |
| Cycle | One round of improvement for a team: goal, ranking, conversation, commitments, reviews. Stored in table `cycles`. |
| Business Goal | One of six business KPIs, picked for each cycle to give context. It never affects ranking. |
| Conversation kit | What step 2 produces: agenda, Manager Self-Reflection Questions, Questions to Explore, Gallup guidance with its sources, past actions and reviews. |
| Decline Indicator | A flag on an item whose change since the previous survey, as displayed, is −0.15 or lower. It never affects ranking. |
| Synthetic Benchmark | Percentiles we simulated. They always carry this name as their label. |
| Decision History | Every confirmed record of a team, across all its cycles. |
| Draft / record | Model output and edits the manager has not confirmed are drafts. What the manager confirms becomes a record (3.2). |

## 1. What the product does

A manager uses the app to turn one team's Gallup Q12 survey results into a team conversation, a few commitments that each have an owner, and regular check-ins. One cycle has six steps across four screens.

Code computes every number, runs the ranking, moves the cycle from step to step and writes all data. The language model only understands requests and writes wording. The model:

- never sees raw statistics (9.3);
- never explains *why* a score changed;
- never comes up with possible causes;
- never decides actions for the team;
- never judges whether an action worked;
- never writes data;
- never sees or infers anything about individual employees.
