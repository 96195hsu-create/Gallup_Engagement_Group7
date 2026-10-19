"""Cleaned layer v1.0, one command: raw -> cleaned -> star + agg -> agent database -> checks.

    uv run python pipeline/run_all.py   (from backend/)

Deletes the old outputs first, so a rerun gives the same result. Raw (data/raw/data/) is never written.
Outputs (git-ignored): data/cleaned/csv/, data/cleaned/cleaning_log.csv, data/cleaned/engagement_clean.sqlite,
data/cleaned/agent_readonly.sqlite.
"""

from __future__ import annotations

import importlib.util
import shutil
import sqlite3
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import config  # noqa: E402
from pipeline import checks  # noqa: E402

OUT = config.CLEANED_DIR
CLEAN_DB = OUT / "engagement_clean.sqlite"
AGENT_DB = OUT / "agent_readonly.sqlite"
RAW_DB = config.DATASET_DIR / "data" / "engagement_raw.sqlite"
VERSION = "v1.0"


def _step1():
    spec = importlib.util.spec_from_file_location("clean01", HERE / "01_clean.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> list[str]:
    if not RAW_DB.exists():
        raise SystemExit("Raw data not found. Unzip Dataset_v3.4.zip into data/raw/ (README, Setup step 1).")
    if OUT.exists():
        shutil.rmtree(OUT)

    step1 = _step1()
    frames, log = step1.clean()                       # 01: fix values (stops on anything unknown)
    step1.write(frames, log, OUT)

    con = sqlite3.connect(CLEAN_DB)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((HERE / "02_clean_schema.sql").read_text())   # 02: strict schema
    with con:
        con.executemany("INSERT INTO _dataset_metadata VALUES (?,?,?)", step1.raw_metadata())
        con.executemany("INSERT INTO _dataset_metadata VALUES ('ALL', ?, ?)", [
            ("cleaned_layer_version", VERSION), ("cleaned_on", date.today().isoformat()),
            ("cleaning_changes", str(len(log)))])
        for table, df in frames.items():
            marks = ",".join("?" * len(df.columns))
            con.executemany(f"INSERT INTO {table} ({','.join(df.columns)}) VALUES ({marks})", step1.typed(table, df))
    con.executescript((HERE / "03_star.sql").read_text())            # 03: dim / fact
    con.executescript((HERE / "04_agg.sql").read_text())             # 04: agg
    con.execute(f"ATTACH DATABASE '{AGENT_DB}' AS agent")
    con.executescript((HERE / "05_agent_extract.sql").read_text())   # 05: agent database
    con.commit()
    con.close()

    return checks.run(CLEAN_DB, AGENT_DB, RAW_DB, log)                # any failure raises


if __name__ == "__main__":
    for line in main():
        print("ok ", line)
    print(f"cleaned layer {VERSION} built in {OUT.relative_to(config.REPO)}/ (synthetic demo data)")
