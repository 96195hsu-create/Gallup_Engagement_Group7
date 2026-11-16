"""Product success measures (SPEC 4 item 14, SPEC 15.3 Metrics page). Counts across teams, never per named team; the
page labels them "Simulated demo data". A plan = a cycle (not deleted) with a current meeting record.

- Conversation rate = teams with a meeting record whose meeting date is within KPI_CONVERSATION_DAYS after their
  ranking survey's date / teams whose current survey passes MIN_N.
- Shared ownership rate = plans with at least one confirmed, non-retired commitment owned by someone other than the
  manager / all plans.
- Review completion rate = reviews due in the window and completed / reviews due in the window. Window = the current
  survey's date to today() (TBD). A rescheduled review uses its new date; reviews not yet due are left out; an overdue
  review without a review record counts as not completed.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

import config
from core import clock
from core.results import check_min_n, current_survey_id


def _rate(part: int, whole: int) -> dict:
    pct = None if not whole else f"{(Decimal(100 * part) / Decimal(whole)).quantize(Decimal(1), rounding=ROUND_HALF_UP)}%"
    return {"numerator": part, "denominator": whole, "rate": pct}


def compute_product_kpis(con: sqlite3.Connection) -> dict:
    today = clock.today().isoformat()
    survey = current_survey_id(con, today)
    window_start = con.execute("SELECT date FROM surveys WHERE survey_id=?", (survey,)).fetchone()["date"] if survey else today
    teams = [r["team_id"] for r in con.execute("SELECT team_id FROM teams ORDER BY team_id")]
    eligible = {t for t in teams if survey and check_min_n(con, t, survey)}

    plans = con.execute(
        "SELECT c.*, rec.json AS meeting, s.date AS survey_date FROM cycles c "
        "JOIN records rec ON rec.cycle_id=c.cycle_id AND rec.kind='meeting' AND rec.replaced_by IS NULL "
        "LEFT JOIN rankings r ON r.ranking_id=c.ranking_id LEFT JOIN surveys s ON s.survey_id=r.survey_id "
        "WHERE c.deleted_on IS NULL").fetchall()

    talked = set()
    for p in plans:
        held = json.loads(p["meeting"]).get("meeting_date")
        if p["team_id"] in eligible and held and p["survey_date"] and \
                date.fromisoformat(p["survey_date"]) <= date.fromisoformat(held) <= \
                date.fromisoformat(p["survey_date"]) + timedelta(days=config.KPI_CONVERSATION_DAYS):
            talked.add(p["team_id"])

    shared = sum(1 for p in plans if con.execute(
        "SELECT 1 FROM commitments WHERE cycle_id=? AND retired=0 AND owner_member_id IS NOT NULL AND owner_is_manager=0",
        (p["cycle_id"],)).fetchone())

    due = done = 0
    for p in plans:
        reviews = {json.loads(r["json"]).get("review_round"): json.loads(r["json"]) for r in con.execute(
            "SELECT json FROM records WHERE cycle_id=? AND kind='review' AND replaced_by IS NULL", (p["cycle_id"],))}
        for rnd, review in reviews.items():  # earlier rounds: due when they were held
            if rnd != p["review_round"] and window_start <= (review.get("held_date") or "") <= today:
                due, done = due + 1, done + 1
        on = p["next_review_date"]  # the current round, at its (possibly rescheduled) date
        if on and window_start <= on <= today:
            due += 1
            done += p["review_round"] in reviews

    return {"label": "Simulated demo data", "window": {"from": window_start, "to": today},
            "conversation_days": config.KPI_CONVERSATION_DAYS,
            "conversation_rate": _rate(len(talked), len(eligible)),
            "shared_ownership_rate": _rate(shared, len(plans)),
            "review_completion_rate": _rate(done, due)}
