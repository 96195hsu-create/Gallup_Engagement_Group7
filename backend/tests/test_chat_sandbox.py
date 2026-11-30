"""Task 04 section 5 / SPEC v1.7 3.4, 8.3: the Text-to-SQL sandbox."""

import pytest

import config
from tools import sandbox
from tools.sandbox import SandboxError


def test_only_the_session_teams_rows(agent_db):
    rows = sandbox.run_sql("T006", "SELECT mean FROM item_scores WHERE item_id = 'Q02' AND year = 2026")["rows"]
    assert rows == [[3.5833333333333335]]
    assert sandbox.run_sql("T006", "SELECT count(*) FROM history")["rows"] == [[1]]  # T099's row is not there
    columns = sandbox.run_sql("T006", "SELECT * FROM item_scores LIMIT 1")["columns"]
    assert "team_id" not in columns and list(columns) == list(sandbox.TABLES["item_scores"])


def test_years_below_min_n_are_removed_with_their_changes(agent_db):
    years = sandbox.run_sql("T006", "SELECT DISTINCT year FROM item_scores ORDER BY year")["rows"]
    assert years == [[2025], [2026]]
    assert sandbox.run_sql("T006", "SELECT DISTINCT year FROM level_scores")["rows"] == [[2026]]
    assert sandbox.run_sql("T006", "SELECT count(*) FROM kpis WHERE year = 2024")["rows"] == [[0]]
    # 2025's change against the hidden 2024 is gone; 2026's change against 2025 stays
    changes = sandbox.run_sql("T006", "SELECT year, change_vs_prev FROM item_scores WHERE item_id = 'Q02' ORDER BY year")
    assert changes["rows"] == [[2025, None], [2026, -0.23484848484848486]]


@pytest.mark.parametrize("sql", [
    "DELETE FROM item_scores",
    "UPDATE item_scores SET mean = 5",
    "INSERT INTO kpis VALUES (2026, 'x', 1, 'y')",
    "DROP TABLE overall",
    "PRAGMA table_info(item_scores)",
    "ATTACH DATABASE 'x.db' AS y",
    "SELECT 1; DELETE FROM item_scores",
    "SELECT 1; SELECT 2",
])
def test_non_select_and_multiple_statements_are_refused(agent_db, sql):
    with pytest.raises(SandboxError):
        sandbox.run_sql("T006", sql)
    assert sandbox.run_sql("T006", "SELECT count(*) FROM item_scores")["rows"] == [[9]]


@pytest.mark.parametrize("sql", [
    "SELECT * FROM team_members",
    "SELECT * FROM sqlite_master",
    "SELECT team_id FROM item_scores",
    "SELECT owner_member_id FROM commitments",
    "SELECT * FROM pragma_table_info('item_scores')",
    "SELECT load_extension('x')",
    "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n) SELECT x FROM n",
])
def test_unknown_tables_columns_and_functions_are_refused(agent_db, sql):
    with pytest.raises(SandboxError):
        sandbox.run_sql("T006", sql)


def test_row_cap(agent_db):
    out = sandbox.run_sql("T006", "SELECT a.item_id FROM item_scores a, item_scores b, item_scores c")
    assert len(out["rows"]) == config.SQL_MAX_ROWS == 100 and out["truncated"]
    assert not sandbox.run_sql("T006", "SELECT item_id FROM item_scores")["truncated"]


def test_timeout(agent_db, monkeypatch):
    monkeypatch.setattr(config, "SQL_TIMEOUT_S", 0.05)
    slow = "SELECT count(*) FROM " + ", ".join(f"item_scores t{i}" for i in range(8))
    with pytest.raises(SandboxError, match="too long"):
        sandbox.run_sql("T006", slow)


def test_no_owner_names_or_members_in_the_sandbox(agent_db):
    assert sandbox.run_sql("T006", "SELECT DISTINCT assigned FROM commitments ORDER BY 1")["rows"] == [["no"], ["yes"]]
    every_column = {c for cols in sandbox.TABLES.values() for c in cols}
    assert not every_column & {"owner", "owner_member_id", "owner_name", "display_name", "member_id", "team_id",
                                "item_text", "c1", "c5"}


def test_missing_agent_db_is_a_safe_error(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "AGENT_DB", tmp_path / "none.db")
    with pytest.raises(SandboxError, match="not available"):
        sandbox.run_sql("T006", "SELECT 1")


def test_built_agent_db_has_the_spec_tables(tmp_path):
    """data/agent.db (task 03 B1) holds exactly the SPEC 3.4 tables, so the sandbox copies it without renaming."""
    if not (config.DATA_DIR / "agent.db").exists():
        pytest.skip("data/agent.db not built (git-ignored)")
    path = config.DATA_DIR / "agent.db"
    out = sandbox.run_sql("T006", "SELECT item_id FROM item_scores WHERE year = 2026 AND picked_this_cycle IS NOT NULL "
                                  "ORDER BY item_id", path)
    assert [r[0] for r in out["rows"]] == ["Q02", "Q07", "Q12"]
    assert sandbox.run_sql("T006", "SELECT count(*) FROM kpis", path)["rows"][0][0] > 0


def test_no_average_or_sum_of_means_or_percentiles(agent_db):
    """Data handbook R4 / Orchestrator manual 7: a multi-year average of means or percentiles is not a statistic."""
    from tools.sandbox import run_sql

    for sql in ("SELECT AVG(mean) FROM item_scores WHERE item_id='Q07'",
                "SELECT sum(percentile) FROM item_scores",
                "SELECT avg(DISTINCT overall_mean) FROM overall",
                # ways around the wording (OPEN_ITEMS #102)
                'SELECT sum("mean") FROM item_scores', "SELECT avg(+mean) FROM item_scores",
                "SELECT avg(1*mean) FROM item_scores", "SELECT avg([mean]) FROM item_scores",
                "SELECT avg(round(mean, 2)) FROM item_scores", "SELECT AVG/**/(mean) FROM item_scores",
                "SELECT sum(m) FROM (SELECT mean AS m FROM item_scores)",
                "WITH x AS (SELECT percentile p FROM item_scores) SELECT total(p) / count(p) FROM x",
                "SELECT avg(mean) OVER () FROM level_scores",
                "SELECT (a.mean + b.mean) / 2 FROM item_scores a JOIN item_scores b ON a.item_id = b.item_id",
                "SELECT a.mean / 2 + b.mean / 2 FROM item_scores a, item_scores b",
                "SELECT (a.x + b.x) / 2 FROM (SELECT mean x FROM overall_x) a, (SELECT mean x FROM item_scores) b"
                .replace("mean x FROM overall_x", "overall_mean x FROM overall"),
                "SELECT (a.mean - -b.mean) / 2 FROM item_scores a, item_scores b"):
        with pytest.raises(SandboxError, match="averages or sums"):
            run_sql("T006", sql)
    # still allowed: counting, highest and lowest, a difference, joining one year to the next, sums of other columns
    for sql in ("SELECT COUNT(*) FROM item_scores", "SELECT max(mean), min(percentile) FROM item_scores",
                "SELECT a.mean - b.mean FROM item_scores a JOIN item_scores b ON a.item_id = b.item_id AND a.year = b.year + 1",
                "SELECT a.mean, b.mean FROM item_scores a JOIN item_scores b ON a.item_id = b.item_id AND b.year + 1 = a.year",
                "SELECT sum(respondents) FROM overall", "SELECT avg(value) FROM kpis WHERE metric = 'quality_score'",
                "SELECT item_id, year, mean FROM item_scores ORDER BY mean DESC",
                "SELECT group_concat(mean) FROM item_scores WHERE item_id = 'Q07'"):
        assert run_sql("T006", sql)["columns"], sql


def test_sql_tool_adapter_runs_the_sandbox_for_the_orchestrator(agent_db):
    """config.SQL_TOOL_PATH -> tools/sql_tool.py: the handoff's sql_tool_adapter gets rows or an error, one team only."""
    import config
    from tools.chat_tools import sql_tool_adapter

    run = sql_tool_adapter(agent_db, "T006", "2026-10-14", config.SQL_TOOL_PATH)
    rows = run("SELECT year, mean FROM item_scores WHERE item_id='Q02' ORDER BY year")["rows"]
    assert [r["year"] for r in rows] == [2025, 2026]  # 2024 has fewer than MIN_N respondents in the fixture
    assert "error" in run("DELETE FROM item_scores") and "error" in run("SELECT * FROM teams")
    assert getattr(run, "check_answer", None) is None  # numbers are checked by guard/chat_output.py instead
