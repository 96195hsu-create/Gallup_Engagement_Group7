# backend/guard/

Checks every input before the model and every output after it (SPEC 9).

| file | what it is |
| --- | --- |
| `input.py` | `validate_input`: length, injection, profanity |
| `output.py` | `validate_output`: rules 1–10 (numbers, quotes, canary, placeholders …) for step-screen modes |
| `chat_output.py` | The chat output check (SPEC 9.4): numbers match tool results at displayed rounding, no causes, individuals, other teams, internals; Gallup claims need a passage; percentiles labelled Synthetic Benchmark, never another comparison group |
| `chat_claims.py` | Part of the chat output check (OPEN_ITEMS #101): a number is not given to another item, and a rise is not called a fall |
| `defaults.py` | Built-in minimum lists from SPEC 9 |
| `wordlists.py` | Merges the built-in lists with the team's lists in `spec/word_lists/` |
