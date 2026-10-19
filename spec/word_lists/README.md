# spec/word_lists/

Lists the input guard uses on every chat message and text field (SPEC 9.1), on top of its built-in minimum lists.
One entry per line; lines starting with `#` are comments. The team owns their content.

| file | what it is |
| --- | --- |
| `profanity_en.txt` | Words that block a message (there is no built-in profanity list) |
| `injection_patterns.txt` | Extra phrases that mark a prompt-injection attempt |
