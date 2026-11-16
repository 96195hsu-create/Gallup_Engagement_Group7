"""SPEC 4 item 14 / 15.3: product success measures and who may see them."""

from core.db import connect
from core.state_machine import run_action
from tests.test_access import signed  # noqa: F401  (fixture)
from tests.test_strict_flow import ANSWERS, _meeting
from tools.product_kpis import compute_product_kpis


def test_measures_count_plans_owners_and_due_reviews(app_db, no_llm):
    with connect() as con:
        empty = compute_product_kpis(con)
        assert empty["label"] == "Simulated demo data"
        assert empty["shared_ownership_rate"] == {"numerator": 0, "denominator": 0, "rate": None}
        assert empty["conversation_rate"]["denominator"] > 0  # teams whose current survey passes MIN_N
        _meeting(con)
        kpis = compute_product_kpis(con)
    assert kpis["shared_ownership_rate"]["denominator"] == 1  # one plan, owners not set: not shared
    assert kpis["shared_ownership_rate"]["numerator"] == 0
    assert kpis["conversation_rate"]["numerator"] == 1  # meeting 2026-10-14, within 30 days of the survey
    assert kpis["review_completion_rate"]["denominator"] == 0  # the review on 2026-11-13 is not due yet


def test_an_overdue_review_counts_until_it_is_recorded(app_db, no_llm, monkeypatch):
    from core import clock
    with connect() as con:
        ids = _meeting(con)
        monkeypatch.setattr(clock, "today", lambda: __import__("datetime").date(2026, 11, 20))
        assert compute_product_kpis(con)["review_completion_rate"] == {"numerator": 0, "denominator": 1, "rate": "0%"}
        run_action(con, "T006", "open_review", {})
        run_action(con, "T006", "confirm_review", {**ANSWERS, "statuses": {str(i): "done" for i in ids}})
        assert compute_product_kpis(con)["review_completion_rate"]["rate"] == "100%"


def test_only_the_demo_presenter_sees_measures_across_teams(signed):  # noqa: F811
    assert signed.get("/api/metrics").status_code == 401
    signed.post("/api/login", json={"account_id": "m-T006"})
    assert signed.get("/api/metrics").status_code == 403
    signed.post("/api/login", json={"account_id": "demo"})
    assert signed.get("/api/metrics").json()["label"] == "Simulated demo data"
