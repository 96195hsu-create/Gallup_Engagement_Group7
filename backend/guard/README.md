# backend/guard/

Checks every input before the model and every output after it (SPEC 9).

| file | what it is |
| --- | --- |
| `input.py` | `validate_input`: length, injection, profanity |
| `output.py` | `validate_output`: rules 1–10 (numbers, quotes, canary, placeholders …) for step-screen modes |
| `chat_check.py` | `check_chat`: the chat output check (SPEC 9.4): numbers match tool results, no causes, names, other teams or internals |
| `defaults.py` | Built-in minimum lists from SPEC 9 |
| `wordlists.py` | Merges the built-in lists with the team's lists in `spec/word_lists/` |
