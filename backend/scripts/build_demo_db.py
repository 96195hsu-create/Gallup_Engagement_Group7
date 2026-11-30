"""The presentation copy (user decision 2026-11-29): data/demo/app.db and agent.db, so the Metrics page ("Is the app
working?", SPEC 15.3) has something to show across teams. data/app.db is only read (mode=ro) and never changed.

The copy starts as data/app.db as it is now, so the teams already in use keep their work. Every other team that
passes MIN_N and has no cycle yet goes through the app's own API with no model (every step uses its fallback), in a
fixed pattern so the three measures come out different:
- 7 in 10 hold their team conversation 14 days after the survey, 1 in 10 after 36 days (a plan, but not within
  KPI_CONVERSATION_DAYS), 2 in 10 hold none;
- 3 in 5 plans give their commitment to a team member, the rest to the manager;
- of the plans whose first review is due, 5 in 6 record it.
Names in the member lists are placeholders ("Member A"...). Run the app on the copy with DB_DIR=data/demo.

    uv run python scripts/build_demo_db.py
"""

from __future__ import annotations

import os
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

PLACEHOLDER_MEMBERS = ["Member A", "Member B", "Member C"]
NOTES = "The team talked about the opportunity and agreed to hold a short weekly check-in on it."


def _no_network() -> None:
    for name in ("GW_AZURE_OPENAI_KEY", "AZURE_OPENAI_API_KEY"):
        os.environ.pop(name, None)
    config.api_key = lambda: None  # this script never reaches Azure
    config.LLM_MODE = "fake"  # the offline FakeLLM has no answers, so every mode uses its fallback


def copy_live(out: Path) -> None:
    """data/app.db -> out/app.db through SQLite's backup, the source opened read-only."""
    out.mkdir(parents=True, exist_ok=True)
    for name in ("app.db", "agent.db"):
        (out / name).unlink(missing_ok=True)
    src = sqlite3.connect(f"file:{config.DATA_DIR / 'app.db'}?mode=ro", uri=True)
    dst = sqlite3.connect(out / "app.db")
    with dst:
        src.backup(dst)
    src.close()
    dst.close()


def _metric(con: sqlite3.Connection, team_id: str) -> str | None:
    have = {r[0] for r in con.execute("SELECT metric_id FROM kpi_values WHERE team_id=? AND year=2026", (team_id,))}
    return next((m for m in config.KPIS if m in have), None)


def fill(http, survey_date: date, today: date) -> dict[str, int]:
    """Walk the teams with no cycle through the app's API in the fixed pattern. Returns what it did."""
    from core.db import connect
    from core.results import check_min_n, current_survey_id

    with connect() as con:
        survey = current_survey_id(con, today.isoformat())
        used = {r[0] for r in con.execute("SELECT DISTINCT team_id FROM cycles")}
        teams = [t for (t,) in con.execute("SELECT team_id FROM teams ORDER BY team_id")
                 if t not in used and check_min_n(con, t, survey) and _metric(con, t)]
        metrics = {t: _metric(con, t) for t in teams}
    done = {"talked": 0, "late": 0, "no_meeting": 0, "shared": 0, "reviews_recorded": 0, "reviews_missed": 0}
    plan = 0
    for i, team in enumerate(teams):
        base = f"/api/teams/{team}"

        def act(action: str, body: dict | None = None) -> dict:
            r = http.post(f"{base}/actions/{action}", json=body or {}).json()
            if r.get("ok") is not True:
                raise RuntimeError(f"{team} {action}: {r.get('message')}")
            return r

        slot = i % 10
        http.get(f"{base}/state")  # the first visit creates the cycle
        act("set_goal", {"metric_id": metrics[team]})
        if slot >= 8:
            done["no_meeting"] += 1
            continue
        held = survey_date + timedelta(days=14 if slot < 7 else 36)
        if held > today:
            done["no_meeting"] += 1
            continue
        members = http.put(f"{base}/members", json={"names": PLACEHOLDER_MEMBERS}).json()["members"]
        manager = next(m["member_id"] for m in members if m["is_manager"])
        helper = next(m["member_id"] for m in members if not m["is_manager"])
        shared = plan % 5 < 3
        item = http.get(f"{base}/results").json()["cards"][1]["item_id"]  # the first opportunity
        act("generate_kit", {"opportunities": [item], "minutes": 30})
        act("organize_notes", {"notes": NOTES, "meeting_date": held.isoformat()})
        review_on = held + timedelta(days=30)
        act("confirm_meeting", {"meeting_date": held.isoformat(), "notes": NOTES, "first_review_date": review_on.isoformat(),
                                "focus_items": [item], "key_points": ["The team agreed to a weekly check-in."],
                                "quotes": [], "commitments": [{"item_id": item, "text": "Hold a short weekly check-in",
                                                               "owner_member_id": helper if shared else manager,
                                                               "due_date": (held + timedelta(days=14)).isoformat()}]})
        done["talked" if slot < 7 else "late"] += 1
        done["shared"] += shared
        if review_on <= today:
            if plan % 6 == 5:
                done["reviews_missed"] += 1
            else:
                cid = http.get(f"{base}/track").json()["commitments"][0]["commitment_id"]
                act("update_progress", {"commitment_id": cid, "progress": "done"})
                act("open_review")
                review = {"held_date": review_on.isoformat(), "answer_did_we_do_it": "Yes", "answer_did_it_help": "Yes",
                          "statuses": {str(cid): "done"}, "summary_text": "The team did the check-in and says it helped."}
                act("confirm_review", review)
                done["reviews_recorded"] += 1
        plan += 1
    return done


def main() -> int:
    if not (config.DATA_DIR / "app.db").exists():
        print("missing data/app.db: build it first (README, Setup)")
        return 1
    out = config.DATA_DIR / "demo"
    copy_live(out)
    _no_network()
    config.APP_DB, config.AGENT_DB = out / "app.db", out / "agent.db"
    config.REQUIRE_LOGIN = False  # the script drives the API as the demo presenter would; no cookie needed

    from fastapi.testclient import TestClient

    from api.main import app
    from core import clock
    from core.db import connect
    from pipeline.build_agent_db import build as build_agent_db
    from tools.product_kpis import compute_product_kpis

    build_agent_db(config.APP_DB, config.AGENT_DB)
    today = clock.today()
    with connect() as con:
        survey_date = date.fromisoformat(con.execute(
            "SELECT date FROM surveys WHERE date<=? ORDER BY date DESC LIMIT 1", (today.isoformat(),)).fetchone()[0])
    print(fill(TestClient(app), survey_date, today))
    build_agent_db(config.APP_DB, config.AGENT_DB)  # the agents' copy follows the new plans
    with connect() as con:
        k = compute_product_kpis(con)
    for name in ("conversation_rate", "shared_ownership_rate", "review_completion_rate"):
        print(f"{name}: {k[name]['rate']} ({k[name]['numerator']} of {k[name]['denominator']})")
    print("Built data/demo/ (data/app.db unchanged). Run the backend with DB_DIR=data/demo to use it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
