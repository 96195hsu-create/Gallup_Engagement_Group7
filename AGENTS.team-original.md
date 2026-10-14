<!-- The team's original AGENTS.md, kept verbatim. The first line of the file we received was corrupted and is
     reconstructed here. The binding rules for coding agents are in AGENTS.md (this text plus the approved stack
     change). "docs/SPEC.md" below now lives at the repo root: SPEC.md. -->
# AGENTS.md

Instructions for AI coding agents (Codex, Claude Code) working in this repository.

## Source of truth

- Build from `docs/SPEC.md`. It is the only normative spec.
- The team's framework doc and Chinese design doc explain the reasoning. They are not build instructions and are not in this repo. If anything you have seen elsewhere disagrees with SPEC.md, follow SPEC.md.
- If SPEC.md marks something TBD, use its stated default, keep it as a named constant in `config.py` with a `# TBD` comment, and list it in your PR description. Do not invent values.
- If SPEC.md does not cover something you need, stop and ask in the PR or issue. Do not guess.

## Hard rules

1. The model never receives raw statistics. Model-callable tools return placeholders and qualitative facts only (SPEC 8.3). Statistical numbers reach the screen only through `fill_placeholders` (SPEC 9.3).
2. Every agent mode has a Pydantic output model. Validate every model response against it, then run `validate_output`.
3. There are exactly five agents (SPEC 7). Agents never read or write database tables and never call other agents. Code passes their inputs, executes their requests, and runs tools through `tools/executor.py`.
4. Tool schemas shown to a model never include `team_id` or `cycle_id`. The executor injects them from the session and ignores them if the model sends them.
5. Only the buttons in SPEC 5.2 change `cycles.step`, and only at their allowed steps. Never lock screens, never grey out buttons, and never let model output change the step, write a record or change a preference.
6. Model output only ever creates drafts, and only code writes them. Never overwrite or delete a record. A record changes only as a new version through "Edit confirmed record" or a new meeting record after "Adjust the plan" (SPEC 3.2, 5.2).
7. Call the model only after a button click or a chat send, never during a Streamlit rerun. Cache only the modes listed in SPEC 10.
8. Use `decimal.Decimal` or `fractions.Fraction` for every computed number that is displayed or compared to a threshold. Read CSVs with `dtype=str`. Means and changes are rounded with `ROUND_HALF_UP` to 2 decimals for display and for the Decline threshold comparison; other formats are in SPEC 2.5. Ranks use method `average`.
9. Q12 item text is verbatim from SPEC 2.1. Never paraphrase it in code, prompts, UI or tests.
10. No individual-level data anywhere. Survey data is team-level answer counts only.
11. Secrets come from environment variables only. Never commit `.env` or `.streamlit/secrets.toml`. Never print or log keys.
12. Allowed dependencies: streamlit, pydantic, pandas, numpy, altair, pypdf, rank-bm25, pytest, openai, python-dotenv. Ask before adding anything else.
13. Every change to `tools/`, `core/`, `guard/` or `llm/` comes with tests. The acceptance tests in SPEC 13 must pass.
14. All user-facing text is English. Every code-generated chat reply, notice and error comes from SPEC 6.3, word for word (agent replies that passed the output guard are shown as written). To add one, add it to SPEC 6.3 in the same PR. Ordinary labels, headers and button names are free.
15. The Business Goal never affects ranking or tie-breaks. Percentiles are always labelled Synthetic Benchmark.
16. Business dates come from `core/clock.today()`, never from `date.today()` directly.

## Humans own these files

Do not write their real content. If one is missing, create a stub whose first line is `# TBD: owned by the team` and say so in the PR.

- `prompts/shared_rules.md` (must contain the literal `{{CANARY}}` token) and the "must not" section of each agent prompt
- `guard/*.txt`, including `profanity_en.txt`. You DO implement the built-in minimum lists in `guard/defaults.py` exactly as listed in SPEC 9 (there is no built-in profanity list). Tests that need profanity use a word list injected by the test.
- expected answers in evaluation scenarios

## Workflow

- One module per branch and pull request. Another team member reviews every PR.
- Run `pytest` before opening a PR. CI runs it on every push and never calls the model.
- In the PR description, list: what you built, which SPEC sections it covers, any TBD defaults you used, and anything in SPEC you found unclear.
