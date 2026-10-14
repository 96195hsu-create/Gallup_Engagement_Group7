"""Regression tests for the 'database is locked' bug and the duplicate active cycles race."""

import json
import threading
import time

from core.db import connect
from core.state_machine import active_cycle, run_action
from llm import client as llm_client
from llm.client import FakeLLM


def test_parallel_first_loads_create_one_active_cycle(app_db):
    barrier = threading.Barrier(6)

    def open_team():
        with connect() as con:
            barrier.wait()
            active_cycle(con, "T001")

    threads = [threading.Thread(target=open_team) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    with connect() as con:
        assert con.execute("SELECT COUNT(*) FROM cycles WHERE team_id='T001' AND status='active'").fetchone()[0] == 1


def test_slow_model_call_does_not_lock_the_database(app_db):
    def slow_cards(_input):
        time.sleep(1.5)
        return json.dumps({"cards": [], "citation_ids": []})  # wrong cards -> fallback, fine here

    llm_client.set_llm(FakeLLM({"Cards": slow_cards}))
    worker = threading.Thread(target=lambda: _set_goal("T006"))
    worker.start()
    time.sleep(0.3)  # set_goal is now waiting on the model
    started = time.monotonic()
    with connect() as con:  # another request writes meanwhile
        active_cycle(con, "T007")
        con.execute("INSERT INTO chat_turns (team_id, ts, role, text) VALUES ('T007', datetime('now'), 'user', 'hi')")
    assert time.monotonic() - started < 1.0
    worker.join()
    llm_client.set_llm(None)


def test_double_click_sets_one_goal(app_db, no_llm):
    threads = [threading.Thread(target=_set_goal, args=("T006",)) for _ in range(3)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    with connect() as con:
        assert con.execute("SELECT COUNT(*) FROM goals").fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM rankings").fetchone()[0] == 1


def _set_goal(team):
    with connect() as con:
        run_action(con, team, "set_goal", {"metric_id": "turnover_rate"})
