"""End-to-end walkthrough with no real model (SPEC 13.3 #28; Evaluation v5.1, 3.1 category I).

Every team is driven through the app's own API, the way the buttons call it: step 1 set goal, step 2 kit, step 5
organize notes and confirm the meeting record, step 6 progress, step 7 open, draft and confirm the review, then
Finish this cycle. Steps 3 and 4 are optional and skipped. A team whose 2026 results are hidden is checked for the
hidden message, no ranking and no model call instead (F-46).

Two modes, never the network:
- `fake`: a FakeLLM gives each step-screen mode a valid answer for that team, so the AI path and its checks run;
- `fallback`: no model at all, so every mode must work on its fallback ("with no key, every page works").

It runs on a fresh database built from data/raw/ in a temporary folder, with DEMO_TODAY 2026-10-14; data/app.db and
data/agent.db are never touched.

    uv run python scripts/demo_walkthrough.py               # both modes, every team
    uv run python scripts/demo_walkthrough.py --mode fake --team T006
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

os.environ["DEMO_TODAY"] = "2026-10-14"  # Evaluation v5.1, 0.6: every expected date assumes this demo date
os.environ["REQUIRE_LOGIN"] = "0"  # the script drives the API directly, with no cookie (sign-in: 2026-11-16)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402  (loads .env; run() removes the key before anything else)

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402
from core.db import connect  # noqa: E402
from core.messages import msg  # noqa: E402
from core.results import team_results  # noqa: E402
from llm import client as llm_client  # noqa: E402
from llm.client import FakeLLM  # noqa: E402
from tools.ranking import rank_items  # noqa: E402

SURVEY = "2026-Annual"
MEETING = "2026-10-14"
FIRST_REVIEW = "2026-11-13"
DUE = "2026-10-28"
QUOTE = "The manager will start it by October 28, 2026."
NOTES = f"The team talked about the opportunity and agreed to hold a short weekly check-in on it. {QUOTE}"
TYPED_SUMMARY = "The team did the check-in and says it helped."
# every page the front end reads for a team; each must answer, in both modes and for hidden teams
PAGES = ("state", "results", "scores", "history", "invite", "input", "form", "carryovers", "kit", "meeting", "track",
         "review", "view", "members", "chat")
OUT_DIR = Path(__file__).resolve().parents[1] / "evals" / "results"
MODES = ("fake", "fallback")


class Failed(Exception):
    pass


def _check(ok: bool, what: str) -> None:
    if not ok:
        raise Failed(what)


def _fake_for(strength: str, opportunity: str, second: str) -> FakeLLM:
    """Valid answers for this team's three items; the app's checks still run on every one of them."""
    cards = {"cards": [{"item_id": i, "role": r, "why": "It was picked by the ranking rule, with mean and percentile "
                                                        "ranks weighted equally.", "goal_context": None,
                        "goal_context_citation_ids": [], "past_actions_summary": None}
                       for i, r in ((strength, "strength"), (opportunity, "opportunity"), (second, "opportunity"))],
             "explanation": {"text": "Each item is ranked by its mean and its percentile, equally."}, "citation_ids": []}
    kit = {"goal_framing": None, "goal_framing_citation_ids": [],
           "agenda": [{"title": "What works well", "minutes": 5, "purpose": "Start with the strength."},
                      {"title": "Opportunity", "minutes": 20, "purpose": "Hear how the team sees this item."},
                      {"title": "Next steps", "minutes": 5, "purpose": "Agree on one or two actions."}],
           # required when a ticked item is manager-driven (Q04, Q05, Q06, Q11); the app empties it otherwise
           "self_reflection": [{"item_id": None, "text": "What could I do differently before the meeting?",
                                "source": "project", "citation_ids": []}],
           "questions_to_explore": [{"item_id": opportunity, "text": "What would help us most here?",
                                     "source": "project", "citation_ids": []}],
           "follow_ups": [], "guidance": [], "citation_ids": []}
    draft = {"key_points": ["The team agreed to hold a short weekly check-in."], "quotes": [],
             "focus_items": [opportunity], "first_review_date": None, "first_review_date_is_suggestion": False,
             "commitments": [{"text": "Hold a short weekly check-in", "item_id": opportunity, "due_date": DUE,
                              "due_date_is_suggestion": False, "answers_quote": QUOTE, "is_suggestion": False,
                              "is_assigned_action": True}],
             "suggestions": [], "possible_names": [], "citation_ids": []}
    summary = {"text": "The check-in is done and the team says it helped. It is too early to say more.",
               "citation_ids": []}
    return FakeLLM({"Cards": json.dumps(cards), "Kit": json.dumps(kit), "MeetingDraft": json.dumps(draft),
                    "ReviewSummary": json.dumps(summary)}, deployment="fake-walkthrough")


def _metric(con: sqlite3.Connection, team_id: str) -> str | None:
    have = {r[0] for r in con.execute("SELECT metric_id FROM kpi_values WHERE team_id=? AND year=2026", (team_id,))}
    return next((m for m in config.KPIS if m in have), None)


def _calls(con: sqlite3.Connection, team_id: str) -> dict[str, str]:
    """Per step-screen mode: 'ai' if a model answer passed the checks, else 'fallback'."""
    out: dict[str, str] = {}
    for mode, guard in con.execute("SELECT mode, guard_result_json FROM agent_calls WHERE team_id=? ORDER BY call_id",
                                   (team_id,)):
        ok = bool(guard) and json.loads(guard).get("ok") is True
        out[mode] = "ai" if ok or out.get(mode) == "ai" else "fallback"
    return out


def walk(http: TestClient, team_id: str, mode: str) -> dict:
    """One team through the whole cycle. Returns expected, result, failed_check and what each AI mode used."""
    base = f"/api/teams/{team_id}"

    def act(action: str, body: dict | None = None) -> dict:
        r = http.post(f"{base}/actions/{action}", json=body or {}).json()
        _check(r.get("ok") is True, f"{action}: {r.get('message')}")
        return r

    def stage() -> int:
        """The flow's scale (core/state_machine.py stage): 1 goal set, 2 kit, 3 notes, 4 tracking, 5 review open."""
        return http.get(f"{base}/state").json()["cycle"]["stage"]

    def every_page() -> None:
        broken = [p for p in PAGES if http.get(f"{base}/{p}").status_code != 200]
        _check(not broken, f"pages that did not load: {broken}")

    with connect() as con:
        res = team_results(con, team_id, SURVEY)
        metric = _metric(con, team_id)
    expected = "hidden" if res.hidden else "complete"
    llm_client.set_llm(None)
    try:
        if res.hidden:
            if metric:
                act("set_goal", {"metric_id": metric})
            view = http.get(f"{base}/results").json()
            _check(view.get("hidden") is True and "cards" not in view, "results are not hidden")
            _check(view.get("hidden_message") == msg("RESULTS_HIDDEN"), "not the RESULTS_HIDDEN message (F-46)")
            every_page()
            with connect() as con:
                _check(con.execute("SELECT COUNT(*) FROM rankings WHERE team_id=?", (team_id,)).fetchone()[0] == 0,
                       "a ranking was written")
                _check(not _calls(con, team_id), "the model was called")
            return {"expected": expected, "result": "pass", "failed_check": "", "ai_modes": ""}

        _check(metric is not None, "no KPI with 2026 data")
        r = rank_items(list(res.items.values()), SURVEY)
        strength, opp, second = r.strength.item_id, r.opportunities[0].item_id, r.opportunities[1].item_id
        if mode == "fake":
            llm_client.set_llm(_fake_for(strength, opp, second))

        http.get(f"{base}/state")  # first visit creates the cycle
        act("set_goal", {"metric_id": metric})
        cards = http.get(f"{base}/results").json().get("cards") or []
        _check([c["item_id"] for c in cards] == [strength, opp, second], "step 1 cards are not the three picks")
        _check(stage() == 1, "set goal did not leave the cycle on step 1")

        act("generate_kit", {"opportunities": [opp], "minutes": 30})
        kit = http.get(f"{base}/kit").json()["draft"]
        _check(bool(kit), "step 2: no kit")
        agenda = (kit.get("kit") or kit).get("agenda") or []
        _check(sum(int(a.get("minutes", 0)) for a in agenda) == 30, "step 2: agenda does not total 30 minutes")

        act("organize_notes", {"notes": NOTES, "meeting_date": MEETING})
        meeting = http.get(f"{base}/meeting").json()
        draft = meeting["draft"] or {}
        _check(bool(draft), "step 5: no meeting draft")
        _check(draft.get("first_review_date") == FIRST_REVIEW, "step 5: first review is not meeting date + 30 days")
        if mode == "fake":  # the manager keeps the AI draft's commitment, as the screen sends it
            _check([c["text"] for c in draft.get("commitments", [])] == ["Hold a short weekly check-in"],
                   "step 5: the agreed commitment is not in the draft")
            rows = [{"item_id": c["item_id"], "text": c["text"], "owner_member_id": None, "due_date": c["due_date"]}
                    for c in draft["commitments"]]
        else:  # no model: the manager types the commitment
            rows = [{"item_id": opp, "text": "Hold a short weekly check-in", "owner_member_id": None, "due_date": DUE}]
        act("confirm_meeting", {"meeting_date": MEETING, "notes": NOTES, "first_review_date": FIRST_REVIEW,
                                "focus_items": [opp], "key_points": ["The team agreed to a weekly check-in."],
                                "quotes": [], "commitments": rows})
        _check(stage() == 4, "Confirm meeting record did not move to step 6")
        track = http.get(f"{base}/track").json()
        _check(len(track["commitments"]) == 1, "step 6: the commitment is not tracked")
        cid = track["commitments"][0]["commitment_id"]
        act("update_progress", {"commitment_id": cid, "progress": "done"})

        act("open_review")
        _check(stage() == 5, "Open the review did not move to step 7")
        review = {"held_date": MEETING, "answer_did_we_do_it": "Yes", "answer_did_it_help": "Yes",
                  "statuses": {str(cid): "done"}, "summary_text": TYPED_SUMMARY}
        act("draft_review_summary", review)
        drafted = http.get(f"{base}/review").json()["draft"] or {}
        # with a model the AI draft replaces the box; without one the manager's own text is kept (SPEC 7.4)
        got = drafted.get("summary_text")
        _check(bool(got) and (got != TYPED_SUMMARY) == (mode == "fake"), "step 7: review summary not drafted or kept")
        act("confirm_review", {**review, "summary_text": drafted["summary_text"]})
        act("new_focus")

        with connect() as con:
            first = con.execute("SELECT cycle_id FROM cycles WHERE team_id=? ORDER BY cycle_id LIMIT 1",
                                (team_id,)).fetchone()[0]
            kinds = {k for (k,) in con.execute("SELECT kind FROM records WHERE cycle_id=?", (first,))}
            calls = _calls(con, team_id)
        missing = {"meeting", "plan_check", "review", "decision", "cycle_close"} - kinds
        _check(not missing, f"records missing: {sorted(missing)}")
        state = http.get(f"{base}/state").json()["cycle"]
        _check(state["step"] == 1 and state["cycle_number"] == 2, "Finish this cycle did not start cycle 2 at step 1")
        every_page()
        if mode == "fake":
            fell_back = sorted(m for m, how in calls.items() if how != "ai")
            _check(not fell_back, f"FakeLLM answer did not pass the checks: {fell_back}")
        return {"expected": expected, "result": "pass", "failed_check": "",
                "ai_modes": " ".join(f"{m}={how}" for m, how in sorted(calls.items()))}
    except Failed as e:
        return {"expected": expected, "result": "fail", "failed_check": str(e), "ai_modes": ""}
    finally:
        llm_client.set_llm(None)


def _fresh_db(folder: Path) -> None:
    from pipeline.build_app_db import build

    config.APP_DB = folder / "app.db"
    config.AGENT_DB = folder / "agent.db"
    build(config.APP_DB, run_cleaning=not (config.DATA_DIR / "cleaned" / "engagement_clean.sqlite").exists())


def _no_network() -> None:
    for name in ("GW_AZURE_OPENAI_KEY", "AZURE_OPENAI_API_KEY"):
        os.environ.pop(name, None)
    config.api_key = lambda: None  # belt and braces: this script never reaches Azure


def run(modes=MODES, teams: list[str] | None = None, out_dir: Path = OUT_DIR, date: str = "") -> list[dict]:
    _no_network()
    rows = []
    for mode in modes:
        with tempfile.TemporaryDirectory() as tmp:
            _fresh_db(Path(tmp))
            if mode == "fallback":
                config.LLM_MODE = "fake"  # the offline FakeLLM has no answers, so every mode uses its fallback
            http = TestClient(app)
            with connect() as con:
                names = dict(con.execute("SELECT team_id, team_name FROM teams ORDER BY team_id").fetchall())
            for team_id in teams or names:
                rows.append({"mode": mode, "team_id": team_id, "team_name": names[team_id],
                             **walk(http, team_id, mode)})
    if date:
        out_dir.mkdir(parents=True, exist_ok=True)
        with (out_dir / f"walkthrough_{date}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return rows


def main() -> int:
    if not (config.DATASET_DIR / "data").exists():
        print("missing data/raw/data/: add the dataset first (README, Setup)")
        return 1
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=MODES)
    p.add_argument("--team", action="append")
    a = p.parse_args()
    from datetime import date

    stamp = "" if a.team else date.today().isoformat()  # a full run is written to evals/results/
    rows = run((a.mode,) if a.mode else MODES, a.team, date=stamp)
    for mode in sorted({r["mode"] for r in rows}):
        mine = [r for r in rows if r["mode"] == mode]
        for kind in ("complete", "hidden"):
            group = [r for r in mine if r["expected"] == kind]
            passed = sum(r["result"] == "pass" for r in group)
            print(f"{mode:8} {kind:8} {passed}/{len(group)} passed")
        for r in mine:
            if r["result"] != "pass":
                print(f"  FAIL {r['team_id']} {r['team_name']}: {r['failed_check']}")
    if stamp:
        print(f"written: evals/results/walkthrough_{stamp}.csv")
    return 0 if all(r["result"] == "pass" for r in rows) else 2


if __name__ == "__main__":
    sys.exit(main())
