"""Who may see which team (judges' feedback, 2026-11-16): a manager sees only the teams they manage.

Demo accounts, no passwords (the app holds no real credentials): one manager account per team, and a demo presenter
account that sees every team. Signing in sets a signed session cookie; every team API checks it (api/main.py). Team
members never sign in: the step 4 form and the step 7 team check stay open by their links.
"""

from __future__ import annotations

import hashlib
import hmac
import sqlite3

import config

COOKIE = "envolai_session"
DEMO = "demo"


def accounts(con: sqlite3.Connection) -> list[dict]:
    teams = con.execute("SELECT team_id, team_name FROM teams ORDER BY team_name").fetchall()
    return [{"account_id": DEMO, "name": "Demo presenter", "teams": "all"}] + [
        {"account_id": f"m-{t['team_id']}", "name": f"Manager of {t['team_name']}", "teams": [t["team_id"]]}
        for t in teams]


def _signature(account_id: str) -> str:
    return hmac.new(config.SESSION_SECRET.encode(), account_id.encode(), hashlib.sha256).hexdigest()


def token(account_id: str) -> str:
    return f"{account_id}.{_signature(account_id)}"


def account_of(cookie: str | None) -> str | None:
    """The account a session cookie belongs to, or None (missing, edited or from another secret)."""
    if not cookie or "." not in cookie:
        return None
    account_id, signature = cookie.rsplit(".", 1)
    return account_id if hmac.compare_digest(signature, _signature(account_id)) else None


def allowed_teams(con: sqlite3.Connection, account_id: str | None) -> set[str] | None:
    """The teams an account may see: None = every team (demo presenter); an empty set = none (unknown account)."""
    if account_id == DEMO:
        return None
    match = next((a for a in accounts(con) if a["account_id"] == account_id), None)
    return set(match["teams"]) if match else set()


def may_see(con: sqlite3.Connection, account_id: str | None, team_id: str) -> bool:
    teams = allowed_teams(con, account_id)
    return teams is None or team_id in teams
