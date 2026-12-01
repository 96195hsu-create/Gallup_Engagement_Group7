"""OPEN_ITEMS #110: live AI monitoring and what becomes of AI suggestions. No model call."""

import json
from datetime import datetime, timedelta, timezone

import config
from core.db import connect
from core.records import new_draft
from tests.test_access import signed  # noqa: F401  (fixture)
from tests.test_strict_flow import _meeting
from tools.ai_monitor import compute_ai_monitor
from tools.ai_reliance import compute_ai_reliance, outcomes

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _call(con, guard, output="{}", hours=1, agent="coach", ms=5000):
    con.execute("INSERT INTO agent_calls (ts, team_id, agent, mode, output_json, guard_result_json, latency_ms) VALUES (?,?,?,?,?,?,?)",
                ((NOW - timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S"), "T006", agent, "m", output, json.dumps(guard), ms))


def _keys(con):
    return [a["key"] for a in compute_ai_monitor(con, 1, NOW)["alerts"]]


OK = {"ok": True, "failures": [], "attempt": 0}
FAIL = {"error": "MODEL_UNAVAILABLE"}


def test_calls_are_answered_caught_or_failed(app_db, no_llm, monkeypatch):
    monkeypatch.setattr(config, "api_key", lambda: "k")
    with connect() as con:
        assert compute_ai_monitor(con, 1, NOW)["status"] == "quiet"
        _call(con, OK)
        _call(con, {"ok": False, "failures": ["x"], "attempt": 0})
        _call(con, {"error": "INVALID_OUTPUT"}, output='{"cut off')  # a raw answer that is not JSON
        _call(con, [], json.dumps({"text": "hi", "fixed": None}), agent="orchestrator")
        _call(con, ["bad number"], json.dumps({"text": None, "fixed": "OUTPUT_CHECK_FAILED"}), agent="orchestrator")
        _call(con, [], json.dumps({"text": None, "fixed": "CONTENT_FILTERED"}), agent="orchestrator")
        _call(con, None, json.dumps({"ok": True, "error": None}), agent="rag")
        _call(con, OK, hours=40)  # outside one day
        day, week = compute_ai_monitor(con, 1, NOW), compute_ai_monitor(con, 7, NOW)
    assert (day["calls"], day["answered"], day["caught"], day["failed"]) == (7, 3, 2, 2)
    assert day["answered_rate"] == "43%" and day["slowest"] == "5.0 s" and week["calls"] == 8
    coach = next(a for a in day["agents"] if a["name"] == "Conversation Coach")
    assert coach["calls"] == 3 and coach["errors"] == ["INVALID_OUTPUT"]
    assert "T006" not in json.dumps(day)


def test_alerts_look_at_the_last_day_and_the_worst_comes_first(app_db, no_llm, monkeypatch):
    monkeypatch.setattr(config, "LLM_MODE", "azure")
    monkeypatch.setattr(config, "api_key", lambda: None)
    with connect() as con:
        assert _keys(con) == ["MONITOR_NO_KEY"]
        monkeypatch.setattr(config, "api_key", lambda: "k")
        assert _keys(con) == []
        for _ in range(3):
            _call(con, FAIL, hours=30)  # older than a day: no alert
        assert _keys(con) == []
        _call(con, FAIL)
        _call(con, FAIL)
        assert _keys(con) == []  # two are not yet "down"
        _call(con, {"error": "RATE_LIMITED"})
        out = compute_ai_monitor(con, 1, NOW)
        assert [a["key"] for a in out["alerts"]] == ["MONITOR_DOWN", "MONITOR_QUOTA"] and out["status"] == "down"
        for _ in range(4):
            _call(con, OK, ms=31_000)
        assert _keys(con) == ["MONITOR_FAILED", "MONITOR_QUOTA", "MONITOR_SLOW"]  # answering again, 3 of 7 failed
        _call(con, {"error": "AUTH_ERROR"})
        assert _keys(con)[0] == "MONITOR_REFUSED"


def test_stopped_answers_and_bad_ratings_raise_an_alert(app_db, no_llm, monkeypatch):
    from core import clock, feedback

    monkeypatch.setattr(config, "api_key", lambda: "k")
    with connect() as con:
        for guard in (OK, OK, OK, {"ok": False}, {"ok": False}):
            _call(con, guard)
        feedback.ensure_table(con)
        for _ in range(2):
            con.execute("INSERT INTO feedback (ts, team_id, kind, ref_id, rating) VALUES (?, 'T006', 'chat', 1, -1)",
                        (clock.today().isoformat(),))
        assert _keys(con) == ["MONITOR_CAUGHT", "MONITOR_BAD"]
        assert compute_ai_monitor(con, 1, NOW)["ratings"] == {"good": 0, "fine": 0, "bad": 2}


def test_each_suggestion_is_kept_edited_or_removed_once():
    assert outcomes(["Hold a weekly check-in", "Buy headsets", "Thank someone each Friday"],
                    ["hold a weekly check-in.", "Thank one person each Friday"]) == ["kept", "removed", "edited"]
    assert outcomes(["Same", "Same"], ["Same"]) == ["kept", "removed"]
    assert outcomes(["", "A"], []) == ["removed"]


def test_reliance_compares_the_model_draft_with_the_confirmed_record(app_db, no_llm):
    with connect() as con:
        _meeting(con)
        assert compute_ai_reliance(con)["kept"] == {"numerator": 0, "denominator": 0, "rate": None}  # a fallback is not AI
        rec = con.execute("SELECT * FROM records WHERE kind='meeting'").fetchone()
        final = json.loads(rec["json"])
        agreed = [c["text"] for c in final["commitments"]]
        draft = {"commitments": [{"text": t} for t in [*agreed, "Something nobody wanted"]], "extraction": {"key_points": []}}
        new_draft(con, rec["cycle_id"], "meeting_draft", "model", json.dumps(draft), {})
        out = compute_ai_reliance(con)
        actions = next(p for p in out["parts"] if p["name"] == "Actions")
        assert (actions["kept"], actions["removed"], actions["total"]) == (len(agreed), 1, len(agreed) + 1)
        assert out["untouched"]["numerator"] == 0 and out["untouched"]["denominator"] == 1
        draft["commitments"].pop()
        new_draft(con, rec["cycle_id"], "meeting_draft", "model", json.dumps(draft), {})
        out = compute_ai_reliance(con)
        assert out["untouched"]["rate"] == "100%" and out["user_tests"] == 0
        assert not any(t in json.dumps(out) for t in agreed)  # counts only
        con.execute("UPDATE cycles SET deleted_on='2026-10-14'")
        assert compute_ai_reliance(con)["untouched"]["denominator"] == 0


def test_only_the_demo_presenter_sees_the_monitor(signed):  # noqa: F811
    assert signed.get("/api/monitor").status_code == 401
    signed.post("/api/login", json={"account_id": "m-T006"})
    assert signed.get("/api/monitor").status_code == 403
    signed.post("/api/login", json={"account_id": "demo"})
    assert set(signed.get("/api/monitor").json()) == {"health", "reliance"}
    assert signed.get("/api/monitor?days=3").status_code == 422
