"""Live AI monitoring (OPEN_ITEMS #110) for the demo presenter: how the model is answering now, counted from
`agent_calls`, and an alert when something needs a look. Read-only, no model call, no text, no team.

A row of `agent_calls` is one attempt. It is
- failed: the model gave nothing usable (no key, refused, quota, timeout, filtered, not valid JSON);
- caught: the model answered and a check stopped the text (the output guard, the chat output check);
- answered: the rest.
Alerts always look at the last 24 hours, whatever period the page shows.
"""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from math import ceil

import config
from core.messages import msg

PERIODS = (1, 7, 30)  # days
AGENTS = {"orchestrator": "Ask (chat)", "results_analysis": "Results Analysis", "coach": "Conversation Coach",
          "plan_followup": "Plan & Follow-up", "rag": "Gallup search"}
# errors that mean nobody can get an answer until someone acts
BLOCKING = {"AUTH_ERROR", "DEPLOYMENT_NOT_FOUND"}


def _read(row: sqlite3.Row) -> tuple[str, str | None]:
    """("answered" | "failed" | "caught", the error)"""
    try:
        guard, output = json.loads(row["guard_result_json"] or "null"), json.loads(row["output_json"] or "null")
    except ValueError:  # a cut-off raw answer of a failed attempt is not JSON
        guard, output = json.loads(row["guard_result_json"] or "null"), None
    if isinstance(guard, dict):  # a step mode
        if guard.get("error"):
            return "failed", guard["error"]
        return ("answered", None) if guard.get("ok") else ("caught", None)
    fixed = output.get("fixed") or output.get("error") if isinstance(output, dict) else None  # chat; Gallup search
    if fixed == "OUTPUT_CHECK_FAILED" or (not fixed and guard):
        return "caught", None
    return ("failed", fixed) if fixed else ("answered", None)


def _p95(ms: list[int]) -> int | None:
    return sorted(ms)[ceil(len(ms) * 0.95) - 1] if ms else None


def _seconds(ms: int | None) -> str | None:
    return None if ms is None else f"{(Decimal(ms) / 1000).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)} s"


def _percent(part: int, whole: int) -> str | None:
    return None if not whole else f"{(Decimal(100 * part) / whole).quantize(Decimal(1), rounding=ROUND_HALF_UP)}%"


def _alerts(calls: list[dict], bad: int) -> list[dict]:
    """Worst first. `calls` = the last 24 hours, oldest first (Gallup search left out: it has its own fallback)."""
    out = []
    n, kinds = len(calls), Counter(c["kind"] for c in calls)
    last = calls[-config.MONITOR_DOWN_CALLS:]
    if config.LLM_MODE == "azure" and config.api_key() is None:
        out.append(("high", "MONITOR_NO_KEY", {}))
    elif last and last[-1]["error"] in BLOCKING:
        out.append(("high", "MONITOR_REFUSED", {}))
    elif len(last) == config.MONITOR_DOWN_CALLS and all(c["kind"] == "failed" for c in last):
        out.append(("high", "MONITOR_DOWN", {"count": len(last)}))
    elif n >= config.MONITOR_MIN_CALLS and Decimal(kinds["failed"]) / n >= config.MONITOR_FAILED_SHARE:
        out.append(("look", "MONITOR_FAILED", {"part": kinds["failed"], "count": n}))
    limited = sum(c["error"] == "RATE_LIMITED" for c in calls)
    if limited:
        out.append(("look", "MONITOR_QUOTA", {"count": limited}))
    if n >= config.MONITOR_MIN_CALLS and Decimal(kinds["caught"]) / n >= config.MONITOR_CAUGHT_SHARE:
        out.append(("look", "MONITOR_CAUGHT", {"part": kinds["caught"], "count": n}))
    slow = _p95([c["ms"] for c in calls if c["ms"]])
    if n >= config.MONITOR_MIN_CALLS and slow and slow >= config.MONITOR_SLOW_MS:
        out.append(("look", "MONITOR_SLOW", {"seconds": _seconds(slow)}))
    if bad >= config.MONITOR_BAD_RATINGS:
        out.append(("look", "MONITOR_BAD", {"count": bad}))
    return [{"level": level, "key": key, "text": msg(key, **values)} for level, key, values in out]


def compute_ai_monitor(con: sqlite3.Connection, days: int = 1, now: datetime | None = None) -> dict:
    # agent_calls.ts is the real clock (UTC), not the demo date: this page watches the running app
    now = now or datetime.now(timezone.utc)
    stamp = "%Y-%m-%d %H:%M:%S"
    day_ago = (now - timedelta(days=1)).strftime(stamp)
    start = (now - timedelta(days=days)).strftime(stamp)
    rows = [{"ts": r["ts"], "agent": r["agent"], "ms": r["latency_ms"] or 0, "kind": k, "error": e}
            for r in con.execute("SELECT * FROM agent_calls WHERE ts>=? AND ts<=? ORDER BY call_id",
                                 (min(start, day_ago), now.strftime(stamp))) for k, e in (_read(r),)]
    last_day = [r for r in rows if r["ts"] >= day_ago and r["agent"] != "rag"]
    shown = [r for r in rows if r["ts"] >= start]

    from core import clock, feedback
    feedback.ensure_table(con)
    ratings = Counter(feedback.RATINGS[r["rating"]] for r in con.execute(
        "SELECT rating FROM feedback WHERE ts>?", ((clock.today() - timedelta(days=days)).isoformat(),)))
    bad = con.execute("SELECT COUNT(*) FROM feedback WHERE rating=-1 AND ts>?",
                      ((clock.today() - timedelta(days=1)).isoformat(),)).fetchone()[0]
    alerts = _alerts(last_day, bad)
    kinds = Counter(r["kind"] for r in shown)
    last = con.execute("SELECT MAX(ts) FROM agent_calls").fetchone()[0]
    return {
        "days": days, "checked_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "last_call": last and last.replace(" ", "T") + "Z",
        "status": "down" if any(a["level"] == "high" for a in alerts) else "look" if alerts else "ok" if last_day else "quiet",
        "alerts": alerts, "calls": len(shown), "answered": kinds["answered"], "caught": kinds["caught"], "failed": kinds["failed"],
        "answered_rate": _percent(kinds["answered"], len(shown)), "slowest": _seconds(_p95([r["ms"] for r in shown if r["ms"]])),
        "ratings": {k: ratings[k] for k in ("good", "fine", "bad")},
        "agents": [{"name": name, **{k: c[k] for k in ("answered", "caught", "failed")}, "calls": sum(c.values()),
                    "errors": sorted({r["error"] for r in shown if r["agent"] == a and r["error"]})}
                   for a, name in AGENTS.items() for c in (Counter(r["kind"] for r in shown if r["agent"] == a),)],
    }
