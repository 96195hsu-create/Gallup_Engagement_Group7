"""Who may see which team (judges' feedback, 2026-11-16): a manager sees only the teams they manage.

Demo accounts, no passwords (the app holds no real credentials): one manager account per team, and a demo presenter
account that sees every team. Signing in sets a signed session cookie; every team API checks it (api/main.py). Team
members never sign in: the step 4 form and the step 7 team check stay open by their links.
"""

from __future__ import annotations

import hashlib
import hmac
import sqlite3
import time

import config

COOKIE = "envolai_session"
DEMO = "demo"


def accounts(con: sqlite3.Connection) -> list[dict]:
    teams = con.execute("SELECT team_id, team_name FROM teams ORDER BY team_name").fetchall()
    return [{"account_id": DEMO, "name": "Demo presenter", "teams": "all"}] + [
        {"account_id": f"m-{t['team_id']}", "name": f"Manager of {t['team_name']}", "teams": [t["team_id"]]}
        for t in teams]


def _signature(value: str) -> str:
    return hmac.new(config.SESSION_SECRET.encode(), value.encode(), hashlib.sha256).hexdigest()


def token(account_id: str, now: float | None = None) -> str:
    """account.end.signature: the end is signed too, so a kept cookie stops working by itself (user 2026-11-30: stay
    signed in for SESSION_DAYS; before, the browser dropped the cookie on closing but the value never ended)."""
    value = f"{account_id}.{int((time.time() if now is None else now) + config.SESSION_DAYS * 86400)}"
    return f"{value}.{_signature(value)}"


def account_of(cookie: str | None) -> str | None:
    """The account a session cookie belongs to, or None (missing, edited, ended or from another secret)."""
    if not cookie or cookie.count(".") != 2:
        return None
    value, signature = cookie.rsplit(".", 1)
    if not hmac.compare_digest(signature.encode(), _signature(value).encode()):
        return None
    account_id, end = value.split(".")
    return account_id if end.isdigit() and time.time() < int(end) else None  # real time: not the demo date


def allowed_teams(con: sqlite3.Connection, account_id: str | None) -> set[str] | None:
    """The teams an account may see: None = every team (demo presenter); an empty set = none (unknown account)."""
    if account_id == DEMO:
        return None
    match = next((a for a in accounts(con) if a["account_id"] == account_id), None)
    return set(match["teams"]) if match else set()


def may_see(con: sqlite3.Connection, account_id: str | None, team_id: str) -> bool:
    teams = allowed_teams(con, account_id)
    return teams is None or team_id in teams
