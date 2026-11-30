"""Task 03 B1: app.db in the SPEC v1.7 3.1 tables, the read-only agent.db of 3.4, SPEC 13 tests 16 and 17.

MIN_N is compared with respondents (team decision 2026-10-22, spec/OPEN_ITEMS.md #30), not team size as SPEC says.
"""

import os
import re
import sqlite3
from decimal import ROUND_HALF_UP, Decimal

import pytest

import config
from core.db import connect
from core.results import team_results
from core.state_machine import active_cycle, run_action
from tools.stats import item_mean, overall_mean, round2, to_decimal

# SPEC v1.7 3.1. teams.manager_id is left out (an employee id); earlier_actions adds the dataset's situation and
# notes text for Decision History (spec/OPEN_ITEMS.md #46).
APP_TABLES = {
    "teams": "team_id team_name headcount department department_type region",
    "team_members": "member_id team_id display_name is_manager active",
    "items": "item_id text short_name level manager_driven",
    "surveys": "survey_id year date",
    "team_survey": "team_id survey_id n_respondents n_eligible",
    "item_counts": "team_id survey_id item_id c1 c2 c3 c4 c5",
    "benchmarks": "survey_id item_id team_id percentile",
    "business_years": "year available_on",
    "kpi_values": "team_id year metric_id value",
    "earlier_actions": "action_id team_id item_id decided_on what_was_done owner_role due_date status "
                       "outcome_assessment follow_ups_json team_score org_average situation notes",
    "cycles": "cycle_id team_id cycle_number ranking_id linked_items_json focus_item_ids_json step status close_reason "
              "started_on closed_on next_review_date review_round review_opened reopened_from deleted_on name owner_reminders_on monday_summary_on summary_weekday selected",
    "goals": "goal_id cycle_id metric_id baseline_year baseline_value set_on replaced_on",
    "rankings": "ranking_id team_id survey_id json created_on",
    "carryovers": "carryover_id commitment_id from_cycle_id to_cycle_id choice reason decided_on",
    "reminders": "reminder_id cycle_id commitment_id recipient kind scheduled_on shown",
    "invites": "invite_id cycle_id meeting_date start_time length_min location message sent_on replies_json",
    "input_forms": "form_id cycle_id opened_on closes_at response_count votes_json questions_json",
    "drafts": "draft_id cycle_id kind review_round version source based_on_json json needs_review created_at",
    "records": "record_id cycle_id kind version json frozen_values_json confirmed_on replaced_by",
    "commitments": "commitment_id cycle_id record_id item_id text owner_member_id owner_is_manager due_date "
                   "answers_quote progress status retired",
    "team_view_prefs": "team_id favorite_items_json favorite_charts_json saved_on",
    "chat_turns": "turn_id team_id ts role text screen",
    "ui_events": "event_id ts team_id cycle_id screen action payload_json",
    "agent_calls": "call_id ts team_id agent mode prompt_version deployment input_json tool_calls_json sql_json "
                   "retrieved_chunk_ids output_json guard_result_json latency_ms tokens_in tokens_out",
}

# SPEC v1.7 3.4 sandbox tables; agent.db adds team_id, which the sandbox drops.
AGENT_TABLES = {
    "item_scores": "year item_id level short_name mean change_vs_prev percentile respondents mean_rank "
                   "percentile_rank combined_rank picked_this_cycle",
    "level_scores": "year level mean",
    "overall": "year overall_mean overall_percentile respondents response_rate",
    "kpis": "year metric value direction",
    "commitments": "cycle item_id action_text status due_date assigned",
    "history": "cycle item_id decision_summary date follow_up_label",
}


def _columns(con, table) -> list[str]:
    return [c[1] for c in con.execute(f"PRAGMA table_info({table})")]


def _tables(con) -> set[str]:
    return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}


def test_app_db_has_the_spec_3_1_tables(built_db):
    con = sqlite3.connect(built_db[0])
    for table, cols in APP_TABLES.items():
        assert _columns(con, table) == cols.split(), table
    # v1.5 names and the void LLM cache are gone
    assert not _tables(con) & {"q12_items", "percentile_table", "kpi_periods", "hist_actions", "hist_followups",
                               "hist_decisions", "llm_cache"}


def test_cycles_and_commitments_have_the_v1_7_shape(app_db):
    """OPEN_ITEMS #34: focus items, optional owner and due date, not_started / in_progress / done."""
    with connect() as con:
        cid = active_cycle(con, "T006")["cycle_id"]
        cycle = con.execute("SELECT * FROM cycles WHERE cycle_id=?", (cid,)).fetchone()
        assert (cycle["focus_item_ids_json"], cycle["owner_reminders_on"], cycle["monday_summary_on"]) == ("[]", 1, 1)
        con.execute("INSERT INTO commitments (cycle_id, item_id, text) VALUES (?, 'Q07', 'Weekly check-in')", (cid,))
        row = con.execute("SELECT * FROM commitments").fetchone()
        assert (row["owner_member_id"], row["due_date"], row["progress"], row["status"]) == (None, None,
                                                                                            "not_started", "not_started")
        for bad in ("UPDATE commitments SET status='open'", "UPDATE commitments SET progress='partial'",
                    "UPDATE commitments SET owner_member_id=999999",
                    f"INSERT INTO reminders (cycle_id, recipient, kind, scheduled_on) VALUES ({cid}, 'owner', 'weekly', '2026-11-01')",
                    f"INSERT INTO carryovers (commitment_id, from_cycle_id, choice, decided_on) VALUES (1, {cid}, 'drop', '2026-11-01')"):
            with pytest.raises(sqlite3.IntegrityError):
                con.execute(bad)


def test_16_synthetic_benchmark(built_db):
    """Every stored percentile = the 4.5 formula over the teams with at least MIN_N respondents; none below it."""
    con = sqlite3.connect(built_db[0])
    reportable = {(t, s) for t, s, n in con.execute("SELECT team_id, survey_id, n_respondents FROM team_survey")
                  if n >= config.MIN_N}
    means: dict[tuple[str, str], dict[str, Decimal]] = {}
    for t, s, i, *c in con.execute("SELECT * FROM item_counts"):
        if (t, s) in reportable:
            means.setdefault((t, s), {})[i] = item_mean(*c)
    expected = {}
    for (t, s), m in means.items():
        for item_id in (*config.ITEM_IDS, "OVERALL"):
            mine = overall_mean(m) if item_id == "OVERALL" else m.get(item_id)
            peers = [overall_mean(x) if item_id == "OVERALL" else x.get(item_id)
                     for (t2, s2), x in means.items() if s2 == s]
            peers = [p for p in peers if p is not None]
            if mine is not None:
                share = Decimal(sum(p <= mine for p in peers) * 100) / Decimal(len(peers))
                expected[(s, item_id, t)] = max(1, min(99, int(share.quantize(Decimal(1), rounding=ROUND_HALF_UP))))
    stored = {(s, i, t): p for s, i, t, p in con.execute("SELECT * FROM benchmarks")}
    assert stored == expected
    assert not any((t, s) not in reportable for s, _, t in stored)
    assert ("2026-Annual", "Q12", "T006") in stored and not any(t == "T020" and s == "2026-Annual" for s, _, t in stored)


def _build_agent_db(app_path, tmp_path):
    from pipeline.build_agent_db import build

    out = tmp_path / "agent.db"
    build(app_path, out)
    return out


def _confirmed_commitments(con, team_id):
    """A confirmed meeting record with two commitments (one owned), a draft and an unconfirmed commitment."""
    con.execute("INSERT INTO team_members (team_id, display_name) VALUES (?, 'Ana Lopez'), (?, 'Ben Okafor')",
                (team_id, team_id))
    ana = con.execute("SELECT member_id FROM team_members WHERE display_name='Ana Lopez'").fetchone()[0]
    cid = active_cycle(con, team_id)["cycle_id"]
    con.execute("UPDATE cycles SET focus_item_ids_json='[\"Q07\"]' WHERE cycle_id=?", (cid,))
    rec = con.execute("INSERT INTO records (cycle_id, kind, version, json, confirmed_on) VALUES (?, 'meeting', 1, '{}', "
                      "'2026-10-20')", (cid,)).lastrowid
    con.execute("INSERT INTO commitments (cycle_id, record_id, item_id, text, owner_member_id, due_date, status) VALUES "
                "(?, ?, 'Q07', 'Ana Lopez will run a weekly check-in with ben okafor', ?, '2026-11-14', 'in_progress'), "
                "(?, ?, 'Q07', 'Share the meeting notes', NULL, NULL, 'not_started'), "
                "(?, NULL, 'Q07', 'Unconfirmed idea from a draft', NULL, NULL, 'not_started')",
                (cid, rec, ana, cid, rec, cid))
    con.execute("INSERT INTO drafts (cycle_id, kind, version, source, json, created_at) VALUES "
                "(?, 'meeting_draft', 1, 'model', '{\"secret\": \"draft text\"}', '2026-10-20')", (cid,))


def test_17_agent_db(app_db, tmp_path):
    with connect() as con:
        _confirmed_commitments(con, "T006")
        con.execute("UPDATE team_survey SET n_respondents=3 WHERE team_id='T001' AND survey_id='2025-Annual'")
    agent = sqlite3.connect(_build_agent_db(app_db, tmp_path))

    # exactly the SPEC 3.4 tables and columns (plus team_id)
    assert _tables(agent) == set(AGENT_TABLES)
    for table, cols in AGENT_TABLES.items():
        assert _columns(agent, table) == ["team_id", *cols.split()], table

    # no member list, owner, answer count or draft
    dump = " ".join(str(v) for t in AGENT_TABLES for row in agent.execute(f"SELECT * FROM {t}") for v in row)
    for leak in ("Ana", "Lopez", "Ben", "Okafor", "Demo Manager", "draft text", "Unconfirmed idea"):
        assert not re.search(rf"\b{leak}\b", dump, re.IGNORECASE), leak
    rows = agent.execute("SELECT cycle, item_id, action_text, status, due_date, assigned FROM commitments "
                         "WHERE team_id='T006' ORDER BY action_text").fetchall()
    assert rows == [(1, "Q07", "Share the meeting notes", "not_started", None, "no"),
                    (1, "Q07", "Team member will run a weekly check-in with Team member", "in_progress", "2026-11-14",
                     "yes")]

    # team-years below MIN_N are absent, with every change that uses them
    years = {(t, y) for t, y in agent.execute("SELECT team_id, year FROM overall")}
    assert not years & {("T020", 2026), ("T032", 2026), ("T035", 2026), ("T001", 2025)}
    for table in ("item_scores", "level_scores", "kpis"):
        assert {(t, y) for t, y in agent.execute(f"SELECT DISTINCT team_id, year FROM {table}")} <= years, table
    assert agent.execute("SELECT COUNT(*) FROM item_scores WHERE team_id='T001' AND year=2026 "
                         "AND change_vs_prev IS NOT NULL").fetchone()[0] == 0
    assert agent.execute("SELECT COUNT(*) FROM item_scores WHERE team_id='T006' AND year=2026 "
                         "AND change_vs_prev IS NOT NULL").fetchone()[0] == 13


def test_agent_db_numbers_match_the_app(app_db, tmp_path):
    """Unrounded values computed by code, the same as the step screens (SPEC 3.4 rules)."""
    agent = sqlite3.connect(_build_agent_db(app_db, tmp_path))
    with connect() as con:
        r = team_results(con, "T006", "2026-Annual")
    items = {i: (m, p, pick) for i, m, p, pick in agent.execute(
        "SELECT item_id, mean, percentile, picked_this_cycle FROM item_scores WHERE team_id='T006' AND year=2026")}
    for item_id, stat in r.items.items():
        assert items[item_id][:2] == (float(to_decimal(stat.mean)), stat.percentile), item_id
    assert {i for i, v in items.items() if v[2] == "strength"} == {"Q12"}
    assert {i for i, v in items.items() if v[2] == "opportunity"} == {"Q07", "Q02"}
    mean, pct, n, rate = agent.execute("SELECT overall_mean, overall_percentile, respondents, response_rate FROM overall "
                                       "WHERE team_id='T006' AND year=2026").fetchone()
    assert (str(round2(Decimal(repr(mean)))), pct, n) == ("3.93", 71, 55) and rate == pytest.approx(55 / 68)
    assert agent.execute("SELECT DISTINCT direction FROM kpis WHERE metric='turnover_rate'").fetchall() == [
        ("lower_is_better",)]
    assert agent.execute("SELECT COUNT(*) FROM history WHERE team_id='T006' AND cycle IS NULL").fetchone()[0] > 0


def test_agent_db_is_read_only(app_db, tmp_path):
    path = _build_agent_db(app_db, tmp_path)
    assert not os.access(path, os.W_OK)
    with pytest.raises(sqlite3.OperationalError):
        sqlite3.connect(path).execute("DELETE FROM overall")


def test_agent_db_rebuilt_after_a_confirmed_record(app_db, no_llm):
    """SPEC 3.2: every confirmed record regenerates agent.db (here: the decision record of Change goal, No)."""
    with connect() as con:
        run_action(con, "T006", "set_goal", {"metric_id": "turnover_rate"})
        con.execute("UPDATE cycles SET step=5 WHERE team_id='T006' AND status='active'")
        assert run_action(con, "T006", "change_goal", {"metric_id": "quality_score", "same_discussion": False}).ok
    agent = sqlite3.connect(config.AGENT_DB)
    rows = agent.execute("SELECT cycle, decision_summary FROM history WHERE team_id='T006' AND cycle IS NOT NULL").fetchall()
    assert rows == [(1, "Decision: change goal")]
