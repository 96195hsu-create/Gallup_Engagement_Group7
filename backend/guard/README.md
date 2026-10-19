# backend/guard/

Checks every input before the model and every output after it (SPEC 9).

| file | what it is |
| --- | --- |
| `input.py` | `validate_input`: length, injection, profanity |
| `output.py` | `validate_output`: rules 1–10 (numbers, quotes, canary, placeholders …) |
| `defaults.py` | Built-in minimum lists from SPEC 9 |
| `wordlists.py` | Merges the built-in lists with the team's `.txt` files |
| `injection_patterns.txt`, `profanity_en.txt` | Team-owned word lists, one entry per line (do not write their content) |
