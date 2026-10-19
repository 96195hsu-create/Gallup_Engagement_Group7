# backend/api/

FastAPI app the Next.js frontend talks to (proxied at `/api`). GET endpoints never call the model (AGENTS rule 7).

| file | what it is |
| --- | --- |
| `main.py` | Routes: health, messages, teams, state, results, scores, history, actions (SPEC 5.2 buttons), chat, demo date |
| `views.py` | Read-only payloads for each screen; every number is computed and formatted here, never in the frontend |
