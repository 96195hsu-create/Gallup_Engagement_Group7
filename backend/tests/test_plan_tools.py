"""Plan & Follow-up pure parts: plan check (SPEC 13.1 #7), reminders (13.3 #25), evidence (13.2 #14),
extract_notes contract (9.2 rule 1) and the review_summary input (7.4). No app database, no model."""

import sqlite3
from datetime import date
from decimal import Decimal

import pytest

from agents import plan_followup as pf
from agents.schemas import CommitmentDraft, MeetingDraft, Quote
from core.agent_runner import ModeResult
from guard.output import GuardContext
from tools import evidence, reminders
from tools.plan_check import CommitmentIn, check_plan


# ---------------------------------------------------------------- plan check
def codes(check):
    return [f.code for f in check.flags]


def test_plan_check_spec_cases():
    rows = [CommitmentIn(key=str(i), owner_member_id=i, owner_is_manager=m, due_date=date(2026, 11, 1))
            for i, m in enumerate([True, True, False], start=1)]
    check = check_plan(rows, date(2026, 11, 13))
    assert codes(check) == ["manager_heavy"] and check.manager_count == 2 and check.count == 3
    assert f"{(check.manager_share * 100).quantize(Decimal('1'))}%" == "67%"
    no_owner = rows[:2] + [CommitmentIn(key="3", owner_member_id=None, due_date=date(2026, 11, 1))]
    assert "missing_owner" in codes(check_plan(no_owner, date(2026, 11, 13)))
    assert codes(check_plan([], date(2026, 11, 13))) == ["no_commitments"]
    assert codes(check_plan([], None)) == ["no_commitments", "no_review_date"]


def test_no_owner_is_never_the_manager():
    assert CommitmentIn(key="1", owner_member_id=None, owner_is_manager=True).owner_is_manager is False


def test_name_matching_is_gone():
    import tools.plan_check as plan_check
    assert not hasattr(plan_check, "is_manager")


# ---------------------------------------------------------------- reminders
def db(owner=7, progress="not_started", status="not_started", active="active", owner_on=1, monday_on=1,
       next_review="2026-11-13", review_record=False):
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript("""
    CREATE TABLE cycles (cycle_id INTEGER PRIMARY KEY, status TEXT, owner_reminders_on INTEGER,
      monday_summary_on INTEGER, next_review_date TEXT);
    CREATE TABLE commitments (commitment_id INTEGER PRIMARY KEY, cycle_id INTEGER, owner_member_id INTEGER,
      due_date TEXT, progress TEXT, status TEXT, retired INTEGER DEFAULT 0);
    CREATE TABLE reminders (reminder_id INTEGER PRIMARY KEY, cycle_id INTEGER, commitment_id INTEGER, recipient TEXT,
      kind TEXT, scheduled_on TEXT, shown INTEGER DEFAULT 0);
    CREATE TABLE records (record_id INTEGER PRIMARY KEY, cycle_id INTEGER, kind TEXT);
    """)
    con.execute("INSERT INTO cycles VALUES (1, ?, ?, ?, ?)", (active, owner_on, monday_on, next_review))
    con.execute("INSERT INTO commitments (cycle_id, owner_member_id, due_date, progress, status) VALUES (1,?,?,?,?)",
                (owner, "2026-10-27", progress, status))
    if review_record:
        con.execute("INSERT INTO records (cycle_id, kind) VALUES (1, 'review')")
    return con


def rows(con):
    return [(r["recipient"], r["kind"], r["scheduled_on"]) for r in
            con.execute("SELECT * FROM reminders ORDER BY recipient DESC, scheduled_on")]


@pytest.fixture
def today(monkeypatch):
    monkeypatch.setattr(reminders.clock, "today", lambda: date(2026, 10, 14))


def test_owner_reminders_and_mondays(today):
    con = db()
    reminders.schedule(con, 1)
    assert rows(con) == [
        ("owner", "due_7d", "2026-10-20"), ("owner", "due_1d", "2026-10-26"), ("owner", "overdue", "2026-10-28"),
        ("manager", "monday_summary", "2026-10-19"), ("manager", "monday_summary", "2026-10-26"),
        ("manager", "monday_summary", "2026-11-02"), ("manager", "monday_summary", "2026-11-09")]


def test_no_owner_means_no_owner_reminders(today):
    con = db(owner=None)
    reminders.schedule(con, 1)
    assert {r[0] for r in rows(con)} == {"manager"}


def test_done_progress_writes_nothing(today):
    con = db(progress="done")
    reminders.schedule(con, 1)
    assert rows(con) == []  # no open commitment: no owner reminders and no Monday summary


def test_reviewed_status_wins_over_progress(today):
    con = db(progress="done", status="in_progress", review_record=True)
    reminders.schedule(con, 1)
    assert ("owner", "due_1d", "2026-10-26") in rows(con)


def test_toggles_and_closed_cycle(today):
    con = db(owner_on=0)
    reminders.schedule(con, 1)
    assert {r[0] for r in rows(con)} == {"manager"}
    con = db(monday_on=0)
    reminders.schedule(con, 1)
    assert {r[0] for r in rows(con)} == {"owner"}
    con = db(active="closed")
    reminders.schedule(con, 1)
    assert rows(con) == []


def test_monday_today_counts(monkeypatch):
    monkeypatch.setattr(reminders.clock, "today", lambda: date(2026, 10, 19))  # a Monday
    con = db(next_review="2026-10-19")
    reminders.schedule(con, 1)
    assert ("manager", "monday_summary", "2026-10-19") in rows(con)


def test_the_summary_day_can_be_another_weekday(today):
    con = db()
    con.execute("ALTER TABLE cycles ADD COLUMN summary_weekday INTEGER NOT NULL DEFAULT 0")
    con.execute("UPDATE cycles SET summary_weekday=4")  # Friday
    reminders.schedule(con, 1)
    assert [r[2] for r in rows(con) if r[1] == "monday_summary"] == ["2026-10-16", "2026-10-23", "2026-10-30", "2026-11-06", "2026-11-13"]


# ---------------------------------------------------------------- evidence
def test_kpi_evidence_next_value_for_the_demo():
    years = [(2025, date(2025, 9, 30)), (2026, date(2026, 9, 30))]
    ev = evidence.kpi_evidence("customer_experience_score", "higher", 2026, date(2026, 10, 14), date(2026, 11, 13),
                               years, {2025: Decimal("74.2"), 2026: Decimal("71.8")})
    assert (ev.status, ev.after_year, ev.direction) == ("next_value", None, None)


def test_kpi_evidence_direction_and_same_when_the_displayed_change_is_zero():
    from decimal import ROUND_HALF_UP

    years = [(2026, date(2026, 9, 30)), (2027, date(2027, 9, 30))]
    ev = evidence.kpi_evidence("turnover_rate", "lower", 2026, date(2026, 10, 14), date(2027, 10, 30), years,
                               {2026: Decimal("0.190"), 2027: Decimal("0.150")})
    assert (ev.status, ev.after_year, ev.direction) == ("available", 2027, "better")

    def zero_at_one_decimal(before, after):  # like the app's KPI change formatter for a 1-decimal score
        return (after - before).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP) == 0

    same = evidence.kpi_evidence("quality_score", "higher", 2026, date(2026, 10, 14), date(2027, 10, 30), years,
                                 {2026: Decimal("85.81"), 2027: Decimal("85.79")}, change_is_zero=zero_at_one_decimal)
    assert same.direction == "same"
    worse = evidence.kpi_evidence("quality_score", "higher", 2026, date(2026, 10, 14), date(2027, 10, 30), years,
                                  {2026: Decimal("85.84"), 2027: Decimal("85.76")}, change_is_zero=zero_at_one_decimal)
    assert worse.direction == "worse"  # both display as 85.8, but the displayed change is -0.1


def test_model_view_has_no_values():
    kpi = evidence.KpiEvidence(metric_id="m", before_year=2026, after_year=None, status="next_value", direction=None)
    q12 = [evidence.Q12Evidence(item_id="Q07", before_survey_id="S2026", after_survey_id="S2027")]
    assert evidence.model_view(kpi, q12) == {"kpi": {"status": "next_value", "direction": None}, "q12_items": ["Q07"]}


# ---------------------------------------------------------------- extract_notes contract
NOTES = "Team member said the form is too long. We agreed to simplify the request form. Maybe Priya can help."
CYCLE = [{"item_id": "Q12"}, {"item_id": "Q07"}, {"item_id": "Q02"}]


def draft(**over):
    base = dict(key_points=["The form is long."], quotes=[Quote(text="the form is too long")], focus_items=["Q02"],
                first_review_date=None, first_review_date_is_suggestion=False,
                commitments=[CommitmentDraft(text="Simplify the request form", item_id="Q02", due_date=None,
                                             due_date_is_suggestion=False, answers_quote=None, is_suggestion=False,
                                             is_assigned_action=False)],
                suggestions=[], possible_names=["Priya"], citation_ids=[])
    base.update(over)
    return MeetingDraft(**base)


def run_extract(output):
    calls = []

    def call(*args):
        calls.append(args)
        return ModeResult(output, "model")

    result = pf.extract_notes(call, meeting_date="2026-10-14", notes=NOTES, cycle_items=CYCLE, kit=None,
                              carryovers=[{"text": "Hold a check-in", "item_id": "Q07", "due_date": None,
                                           "owner_member_id": 3}],
                              ctx=GuardContext(mode="extract_notes"))
    return result, calls


def test_valid_draft_passes_and_carryovers_have_no_owner():
    result, calls = run_extract(draft())
    assert result.source == "model"
    assert calls[0][3]["carryovers"] == [{"text": "Hold a check-in", "item_id": "Q07", "due_date": None}]
    assert calls[0][3]["notes"] == f"<notes>{NOTES}</notes>"


@pytest.mark.parametrize("bad", [
    {"focus_items": ["Q05"]},
    {"focus_items": ["Q12", "Q07", "Q02", "Q12"]},
    {"possible_names": ["Morgan"]},
    {"commitments": [CommitmentDraft(text="Do X", item_id="Q09", due_date=None, due_date_is_suggestion=False,
                                     answers_quote=None, is_suggestion=False, is_assigned_action=False)]},
    {"commitments": [CommitmentDraft(text="Do X", item_id="Q02", due_date=None, due_date_is_suggestion=False,
                                     answers_quote=None, is_suggestion=True, is_assigned_action=False)]},
])
def test_contract_failures_fall_back(bad):
    result, _ = run_extract(draft(**bad))
    assert result.source == "fallback" and result.output is None and result.error.startswith("GUARD_FAILED")


# ---------------------------------------------------------------- review_summary input
def test_review_summary_gets_no_values():
    calls = []
    pf.review_summary(lambda *a: calls.append(a) or ModeResult(None, "fallback", "x"),
                      statuses=[{"commitment_id": 1, "text": "Simplify the form", "status": "done", "progress": "done",
                                 "owner_member_id": 3}],
                      answers={"did_we_do_it": "Yes", "did_it_help": "Partly"},
                      kpi_evidence={"status": "next_value", "direction": None}, q12_items=["Q02"],
                      goal_label="Customer experience score", ctx=GuardContext(mode="review_summary"))
    payload = calls[0][3]
    assert payload["statuses"] == [{"text": "Simplify the form", "status": "done"}]
    assert payload["evidence"] == {"kpi": {"status": "next_value", "direction": None}, "q12_items": ["Q02"]}
    with pytest.raises(ValueError):
        pf.review_summary(lambda *a: None, statuses=[], answers={}, kpi_evidence={"status": "available",
                          "direction": "better", "before": "71.8"}, q12_items=[], goal_label=None,
                          ctx=GuardContext(mode="review_summary"))


def test_contract_runs_inside_the_guard():
    from guard.output import validate_output

    _, calls = run_extract(draft())
    ctx = calls[0][4]
    assert len(ctx.extra_checks) == 1
    assert any("Q05" in f for f in validate_output(draft(focus_items=["Q05"]), ctx).failures)
