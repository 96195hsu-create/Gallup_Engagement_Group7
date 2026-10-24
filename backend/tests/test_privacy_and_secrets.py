"""Responsible-AI checks from task 02 section 6 and the Definition of Done."""

import os
import re
import sqlite3
import subprocess


import config
from llm import client


def test_q12_wording_follows_gallup_pdf(built_db):
    con = sqlite3.connect(built_db[0])
    text = dict(con.execute("SELECT item_id, text FROM items"))
    assert text["Q05"] == "My supervisor, or someone at work, seems to care about me as a person."
    assert text["Q09"] == "My associates or fellow employees are committed to doing quality work."
    assert "your company as a place to work" in text["Q00"]
    import pandas as pd

    csv = pd.read_csv(config.DATASET_DIR / "data/survey/q12_items.csv", dtype=str).set_index("item_id")["item_text"]
    assert all(text[i] == csv[i] for i in config.Q12_IDS)


def test_no_secret_or_endpoint_in_tracked_files():
    files = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                           cwd=config.REPO, capture_output=True, text=True).stdout.split()
    key = os.getenv("GW_AZURE_OPENAI_KEY")
    for f in files:
        path = config.REPO / f
        if not path.is_file() or path.suffix in {".png", ".pdf", ".ico", ".svg", ".lock"} or "node_modules" in f:
            continue
        body = path.read_text(errors="ignore")
        assert not (key and key in body), f
        if f.startswith(("docs/reference/", "spec/SPEC/")):
            continue  # instructor facts and the verbatim team SPEC (2.4 "AZURE_ENDPOINT ... Not secret") name the
            # group's resource; they hold no secret. Code, prompts and our own docs are still checked.
        assert not re.search(r"https://gw-sb-\d+\.openai\.azure\.com", body), f


def test_no_secret_in_agent_calls(app_db, fake_llm):
    from fastapi.testclient import TestClient

    from api.main import app

    c = TestClient(app)
    c.post("/api/teams/T006/actions/set_goal", json={"metric_id": "turnover_rate"})
    c.post("/api/teams/T006/chat", json={"message": "Tell me about Q02"})
    con = sqlite3.connect(app_db)
    dump = " ".join(str(v) for row in con.execute("SELECT * FROM agent_calls") for v in row)
    assert "openai.azure.com" not in dump
    key = os.getenv("GW_AZURE_OPENAI_KEY")
    assert not (key and key in dump)


def test_client_without_key_falls_back(no_llm):
    assert client.get_llm() is None


def test_app_db_has_no_row_level_data(built_db):
    con = sqlite3.connect(built_db[0])
    cols = {c[1] for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
            for c in con.execute(f"PRAGMA table_info({t})")}
    assert not cols & {"response_id", "employee_id", "manager_id", "age_band", "tenure_band", "termination_date"}
