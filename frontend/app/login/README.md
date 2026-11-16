# frontend/app/login/

`/login` — Sign in with a demo account: one manager account per team (sees only that team) and a demo presenter (all
teams). No passwords; the back end keeps a signed session cookie (`backend/core/access.py`).

| file | what it is |
| --- | --- |
| `page.tsx` | The account list with a search box |
