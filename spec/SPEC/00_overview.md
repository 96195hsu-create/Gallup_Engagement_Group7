> SPEC v1.3, section 0–1. Cut from the single SPEC.md on 2026-10-19 without changing a word; index: [README.md](README.md).

# State of the Team Agent: Build Specification

Version 1.3 (2026-10-12). Owner: Group 7. Aligned with "State of the Team Agent: Product Narrative and IAF Framework" (Oct 11, 2026).

## 0. How to read this spec

- This file is the **only normative source** for building the app. The team's framework and design docs (kept outside the repo) explain *why*. If they disagree with this spec, **this spec wins**. Do not implement anything that appears only in those docs.
- **MUST / MUST NOT** are hard requirements. **SHOULD** is a strong default.
- Items marked **TBD** are not decided. Do **not** invent a value. Use the stated **default** exactly, keep it in `config.py` as a named constant with a `# TBD` comment, and list it in the PR description.
- If something you need is not in this spec, stop and ask in the PR or issue. Do not guess.
- Reference implementation: **Python 3.11+**. Where behaviour depends on the language (rounding), Python's standard library is the reference.
- All user-facing text, prompts, data labels and code comments are in **English**.

### 0.1 Glossary

| term | meaning |
| --- | --- |
| Cycle | One improvement cycle of a team: goal, ranking, conversation, commitments, reviews. Table `cycles`. |
| Business Goal | One of six business KPIs, chosen per cycle as context. It never affects ranking. |
| Conversation kit | Step 2 output: agenda, Manager Self-Reflection Questions, Questions to Explore, sourced Gallup guidance, past actions and reviews. |
| Decline Indicator | Flag on an item whose displayed change since the previous survey is ≤ −0.15. It never affects ranking. |
| Synthetic Benchmark | Our simulated percentiles. Always labelled with this name. |
| Decision History | All confirmed records of a team across cycles. |
| Draft / record | Model output and unconfirmed manager edits are drafts. What the manager confirms becomes a record (3.2). |

## 1. What the product does

A manager uses the app to turn Gallup Q12 survey results for one team into a team conversation, a few owned commitments, and regular check-ins. One cycle walks through six steps on four screens. Code computes every number, runs the ranking, moves the workflow state and writes all data; the language model only understands requests and writes wording. The model never sees raw statistics (9.3), never explains *why* a score changed, never generates possible causes, never decides actions for the team, never judges whether an action worked, never writes data, and never sees or infers anything about individual employees.

