"""Results Analysis card_rationales (SPEC 7.2): offline, no database, no live model."""

import pytest

from agents import results_analysis as ra
from agents.schemas import Card, Cards
from core.agent_runner import ModeResult
from guard.output import GuardContext

VIEW = {"picks": [
    {"item_id": "Q07", "role": "opportunity", "level": "teamwork", "manager_driven": False, "r_mean": 12, "r_pct": 12,
     "combined": 12, "decided_by": "no_tie", "tied_with": [], "decline_flag": True},
    {"item_id": "Q12", "role": "strength", "level": "growth", "manager_driven": False, "r_mean": 1, "r_pct": 2.5,
     "combined": 1.75, "decided_by": "no_tie", "tied_with": [], "decline_flag": False},
    {"item_id": "Q02", "role": "opportunity", "level": "basic", "manager_driven": False, "r_mean": 10, "r_pct": 11,
     "combined": 10.5, "decided_by": "no_tie", "tied_with": [], "decline_flag": True},
]}
CHUNKS = [{"chunk_id": "d01-p1-1", "doc": "d01", "title": "Hierarchy", "page_or_section": 1, "text": "Teamwork.",
           "score": 2.0}]


def good_cards(**overrides):
    def card(i, role, why):
        return Card(item_id=i, role=role, why=why, goal_context=None, goal_context_citation_ids=[],
                    past_actions_summary=None)
    data = dict(cards=[card("Q12", "strength", "Q12 has the best combined rank (1.75)."),
                       card("Q07", "opportunity", "Q07 has the lowest combined rank (12)."),
                       card("Q02", "opportunity", "Q02 has the second-lowest combined rank (10.5).")],
                explanation={"text": "The two ranks count equally."}, citation_ids=[])
    data.update(overrides)
    return Cards(**data)


def test_picks_are_in_card_order_with_placeholders_and_rank_text():
    picks = ra.picks_from_view(VIEW)
    assert [(p["item_id"], p["role"]) for p in picks] == [("Q12", "strength"), ("Q07", "opportunity"),
                                                          ("Q02", "opportunity")]
    assert picks[0]["r_pct"] == "2.5" and picks[0]["combined"] == "1.75" and picks[1]["combined"] == "12"
    assert picks[2]["mean"] == "{{Q02.mean}}" and picks[2]["percentile"] == "{{Q02.percentile}}"
    assert "3.84" not in str(picks)  # numbers reach the model only as placeholders


def test_ranking_result_shape_is_accepted():
    view = {"strength": {"item_id": "Q12"}, "opportunities": [{"item_id": "Q07"}, {"item_id": "Q02"}]}
    assert [(p["item_id"], p["role"]) for p in ra.picks_from_view(view)] == [
        ("Q12", "strength"), ("Q07", "opportunity"), ("Q02", "opportunity")]


def test_call_contract_and_model_result_passes_through():
    calls = []
    ctx = GuardContext(mode="card_rationales", allowed_chunks={"d01-p1-1": "Teamwork."})
    history = [{"item_id": "Q07", "what_was_done": "Monthly forum", "decided_on": "2025-03", "team_view": "neutral",
                "recorded_team_mean": 3.1, "recorded_org_mean": 3.9, "owner_role": "Manager",
                "situation": "team 3.44 vs organization 3.75", "notes": "Priya ran it"},
               {"item_id": "Q05", "what_was_done": "Other item"}]

    def call(*args):
        calls.append(args)
        return ModeResult(good_cards(), "model")

    result = ra.card_rationales(call, ranking_view=VIEW, goal_label="Customer experience score", chunks=CHUNKS,
                                decision_history=history, ctx=ctx)
    agent, mode, schema, payload, passed_ctx = calls[0]
    assert (agent, mode, schema) == ("results_analysis", "card_rationales", Cards)
    assert passed_ctx.allowed_chunks == ctx.allowed_chunks and len(passed_ctx.extra_checks) == 1  # contract in the guard
    assert ctx.extra_checks == []  # the caller's context is not changed
    assert payload["goal"] == "Customer experience score"
    assert [p["item_id"] for p in payload["picks"]] == ["Q12", "Q07", "Q02"]
    assert "score" not in payload["chunks"][0]
    assert payload["history"] == [{"item_id": "Q07", "what_was_done": "Monthly forum", "decided_on": "2025-03",
                                   "assessment_at_the_time": "neutral"}]  # allow-list: no scores, notes or owners
    assert result.source == "model" and result.output == good_cards()


@pytest.mark.parametrize("error", ["MODEL_UNAVAILABLE", "GUARD_FAILED", "CONTENT_FILTERED"])
def test_runner_fallback_gives_fixed_sentence_on_the_right_cards(error):
    result = ra.card_rationales(lambda *a: ModeResult(None, "fallback", error), ranking_view=VIEW, goal_label=None,
                                chunks=[], decision_history=[], ctx=GuardContext(mode="card_rationales"))
    assert result.source == "fallback" and result.error == error
    assert [(c.item_id, c.role) for c in result.output.cards] == [("Q12", "strength"), ("Q07", "opportunity"),
                                                                 ("Q02", "opportunity")]
    assert all(c.why == ra.CARD_FALLBACK_TEXT and c.goal_context is None for c in result.output.cards)
    assert result.output.explanation is None  # SPEC 7.2: no explanation in the fallback


@pytest.mark.parametrize("bad", [
    lambda: good_cards(explanation=None),  # the model must write the explanation
    lambda: good_cards(cards=[good_cards().cards[0].model_copy(update={"goal_context_citation_ids": ["d01-p1-1"]}),
                              *good_cards().cards[1:]]),  # citation without goal_context
    lambda: good_cards(cards=[good_cards().cards[0].model_copy(update={"why": "Q12 ranks 1.75; Q10 is at 6.75."}),
                              *good_cards().cards[1:]]),  # a rank that is not one of the picks
    lambda: good_cards(explanation={"text": "Q10 sits at 6.75."}),
])
def test_contract_failures_use_the_fallback(bad):
    result = ra.card_rationales(lambda *a: ModeResult(bad(), "model"), ranking_view=VIEW, goal_label=None,
                                chunks=CHUNKS, decision_history=[], ctx=GuardContext(mode="card_rationales"))
    assert result.source == "fallback" and result.error.startswith("GUARD_FAILED")
    assert all(c.why == ra.CARD_FALLBACK_TEXT for c in result.output.cards)


def test_contract_runs_inside_the_guard_so_the_runner_can_regenerate():
    from guard.output import validate_output

    seen = []
    ra.card_rationales(lambda *a: seen.append(a[4]) or ModeResult(None, "fallback", "x"), ranking_view=VIEW,
                       goal_label=None, chunks=CHUNKS, decision_history=[], ctx=GuardContext(mode="card_rationales"))
    bad = good_cards(explanation={"text": "Q10 sits at 6.75."})
    assert any("6.75" in f for f in validate_output(bad, seen[0]).failures)
    assert not any("rank" in f for f in validate_output(good_cards(), seen[0]).failures)


def test_no_ranking_means_no_model_call():
    def call(*args):
        pytest.fail("no ranking must not reach the model")
    result = ra.card_rationales(call, ranking_view={"picks": []}, goal_label=None, chunks=[], decision_history=[],
                                ctx=GuardContext(mode="card_rationales"))
    assert result.source == "fallback" and result.error == "NO_RANKING" and result.output.cards == []


def test_card_chunks_one_search_per_pick_deduplicated_and_trimmed():
    seen = []

    def search(query, item_id=None, k=3, **kw):
        seen.append((query, item_id, k))
        return [{"chunk_id": "d01-p1-1", "text": "Teamwork.", "score": 2.0, "item_ids": ["Q07"]},
                {"chunk_id": f"d03-p2-{item_id}", "text": "Ask the team."}]

    chunks = ra.card_chunks(ra.picks_from_view(VIEW), search, {"Q07": "My opinions seem to count"}, k=3)
    assert ("My opinions seem to count", "Q07", 3) in seen and len(seen) == 3  # the retriever does the fallback
    assert sorted(c["chunk_id"] for c in chunks) == ["d01-p1-1", "d03-p2-Q02", "d03-p2-Q07", "d03-p2-Q12"]
    assert all("score" not in c and "item_ids" not in c for c in chunks)


def test_prompt_file_has_version_and_must_not():
    from pathlib import Path
    text = (Path(__file__).resolve().parents[2] / "spec" / "prompts" / "results_analysis" / "card_rationales.md").read_text()
    assert text.splitlines()[0] == "version: 2" and "## Must not" in text and "{{Q07.percentile}}" in text


def _history_db(path, columns, rows):
    import sqlite3

    con = sqlite3.connect(path)
    con.execute(f"CREATE TABLE history ({', '.join(c + ' TEXT' for c in columns)})")
    con.executemany(f"INSERT INTO history VALUES ({','.join('?' * len(columns))})", rows)
    con.commit()
    con.close()
    return path


def test_history_from_agent_db_is_team_scoped_read_only_and_fails_closed(tmp_path):
    pipeline = _history_db(tmp_path / "pipeline.db",
                           ["team_id", "cycle_no", "item_id", "what_was_done", "decision_month", "outcome_label"],
                           [("T006", None, "Q07", "Started a monthly team forum", "2025-03", "unclear"),
                            ("T999", None, "Q07", "Other team's action", "2025-04", "improved")])
    legacy = _history_db(tmp_path / "legacy.db", ["team_id", "cycle", "item_id", "decision_summary", "date"],
                         [("T006", None, "Q07", "Started a forum", "2025-03")])
    for path in (pipeline, legacy):
        rows = ra.history_from_agent_db(path, "T006")
        assert rows and all(r["team_id"] == "T006" for r in rows)
        model = ra.history_for_model(rows, ["Q07"])
        assert model and all("team_id" not in r for r in model)
    assert ra.history_for_model(ra.history_from_agent_db(pipeline, "T006"), ["Q07"]) == [
        {"kind": "decision", "item_id": "Q07", "what_was_done": "Started a monthly team forum",
         "decision_month": "2025-03", "outcome_label": "unclear"}]
    import sqlite3
    con = sqlite3.connect(pipeline)
    con.execute("CREATE TABLE commitments (team_id TEXT, cycle_no INTEGER, item_id TEXT, action_text TEXT, status TEXT, "
                "due_date TEXT, is_assigned INTEGER)")
    con.executemany("INSERT INTO commitments VALUES (?,?,?,?,?,?,?)",
                    [("T006", 1, "Q07", "Hold a weekly check-in", "done", "2026-10-21", 1),
                     ("T999", 1, "Q07", "Other team", "done", "2026-10-21", 1)])
    con.commit()
    con.close()
    rows = ra.history_for_model(ra.history_from_agent_db(pipeline, "T006"), ["Q07"])
    assert {"kind": "commitment", "item_id": "Q07", "cycle_no": 1, "action_text": "Hold a weekly check-in",
            "status": "done"} in rows and len(rows) == 2  # no due date, no assignment flag, no other team
    assert ra.history_from_agent_db(tmp_path / "missing.db", "T006") == []
    no_team = _history_db(tmp_path / "no_team.db", ["item_id", "what_was_done"], [("Q07", "x")])
    assert ra.history_from_agent_db(no_team, "T006") == []
