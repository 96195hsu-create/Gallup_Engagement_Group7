"""The presentation copy (scripts/build_demo_db.py): DB_DIR points the app at it, and building it never changes
data/app.db."""

import sqlite3
import subprocess
import sys
from pathlib import Path

import config

BACKEND = Path(__file__).resolve().parents[1]


def _paths(env: dict) -> list[str]:
    code = "import config; print(config.APP_DB); print(config.AGENT_DB)"
    out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True, check=True)
    return out.stdout.split()


def test_db_dir_picks_the_database_folder(monkeypatch):
    import os

    env = {k: v for k, v in os.environ.items() if k != "DB_DIR"}
    assert _paths(env) == [str(config.REPO / "data" / "app.db"), str(config.REPO / "data" / "agent.db")]
    assert _paths({**env, "DB_DIR": "data/demo"}) == [str(config.REPO / "data" / "demo" / "app.db"),
                                                       str(config.REPO / "data" / "demo" / "agent.db")]


def test_the_copy_leaves_the_live_database_as_it_was(tmp_path, monkeypatch):
    sys.path.insert(0, str(BACKEND / "scripts"))
    import build_demo_db

    live = tmp_path / "app.db"
    with sqlite3.connect(live) as con:
        con.execute("CREATE TABLE cycles (cycle_id INTEGER)")
        con.execute("INSERT INTO cycles VALUES (1)")
    before = live.read_bytes()
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    build_demo_db.copy_live(tmp_path / "demo")
    with sqlite3.connect(tmp_path / "demo" / "app.db") as con:
        con.execute("INSERT INTO cycles VALUES (2)")  # the copy changes, the source does not
    assert live.read_bytes() == before
