"""M-10 relevance by an LLM judge, checked by one person (Evaluation v5.1, section 3.5 and Part 4).

Run from backend/, after evals/rag_retrieval.py made the sheet:
    uv run python evals/rag_judge.py <sheet>            # the judge labels every passage (one model call per query)
    uv run python evals/rag_judge.py <sheet> --dry-run  # the same without the model (every label 1), to try it out
    uv run python evals/rag_judge.py --score <judged>   # after one person filled human_label on the sampled rows

<sheet> is data/eval/rag_relevance_<date>.csv. The judge uses the app's own client and settings (gpt-5.4 on gw-sb-07,
key from GW_AZURE_OPENAI_KEY only). It writes:
- data/eval/rag_relevance_<date>_judged.csv (git-ignored: it holds Gallup text): judge_label, judge_reason, and
  check_this = yes on a fixed random 20 % of the rows, for a person who did not write this judge to fill human_label;
- backend/evals/results/rag_m10_judge.csv (tracked): ids and labels only, no Gallup text.
M-10 is met when Precision@3 (judge) >= 0.6 and the judge agrees with the person on >= 80 % of the checked rows.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/

from llm.client import AzureLLM, FakeLLM, get_llm  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results" / "rag_m10_judge.csv"
CHECK_SHARE, CHECK_MIN, SEED = 0.2, 10, 20261113
P3_TARGET, AGREE_TARGET = 0.6, 0.8

RUBRIC = """You judge whether passages retrieved from Gallup handouts are relevant to one query.
The query is either a Q12 survey item (the app looks for guidance on that item) or a manager's chat question.
Judge each passage on its own, against the query only.

Label 1 (relevant) only if BOTH are true:
1. Same topic: the passage is about what the query asks. For an item query: the same Q12 item or the idea behind it.
   For a chat question: the thing the question asks about.
2. Usable: a manager could take something concrete from it: an explanation, a practice, a question to ask the
   team, or a reason why it matters.

Label 0 (not relevant) if ANY is true:
- It only lists item names or titles and says nothing about this topic.
- It is about a different item or topic.
- It is a general statement about engagement that would fit any query.
- It is a heading, a table of contents, or a fragment too short to use.

Edge cases: if the topic is mentioned in passing among other topics, label 1 only if the part about this topic is
useful on its own. If unsure, label 0.
Give one short reason per passage (at most 25 words) in your own words; do not copy the passage.
Return one label for every passage, with its rank."""


class Label(BaseModel):
    rank: int
    relevant: Literal[0, 1]
    reason: str = Field(max_length=300)


class Labels(BaseModel):
    labels: list[Label]


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def judge(sheet: Path, dry_run: bool) -> None:
    rows = read(sheet)
    if dry_run:
        llm = FakeLLM(responses={"Labels": lambda inp: json.dumps({"labels": [
            {"rank": p["rank"], "relevant": 1, "reason": "dry run"} for p in json.loads(inp)["passages"]]})})
    else:
        llm = get_llm()
        if not isinstance(llm, AzureLLM):
            sys.exit("No real model: set GW_AZURE_OPENAI_KEY in the environment and do not set LLM_MODE=fake. "
                     "Use --dry-run to try the script without the model.")
    by_query: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_query[r["query_id"]].append(r)

    failed = []
    for qid, group in by_query.items():
        payload = json.dumps({"query": group[0]["query"],
                              "passages": [{"rank": int(r["rank"]), "text": r["passage"]} for r in group]})
        result = llm.structured(instructions=RUBRIC, input=payload, schema=Labels)
        got = {lab.rank: lab for lab in result.output.labels} if result.ok else {}
        for r in group:
            lab = got.get(int(r["rank"]))
            r["judge_label"] = "" if lab is None else lab.relevant
            r["judge_reason"] = (result.error or "no label for this rank") if lab is None else lab.reason
        if not result.ok or len(got) != len(group):
            failed.append(f"{qid} ({result.error or 'labels missing'})")
        print(f"{qid}: {' '.join(str(r['judge_label']) for r in group)}"
              + (f"  [{result.error}]" if result.error else ""))

    n_check = max(CHECK_MIN, math.ceil(CHECK_SHARE * len(rows)))
    sampled = set(random.Random(SEED).sample(range(len(rows)), min(n_check, len(rows))))
    for i, r in enumerate(rows):
        r["check_this"] = "yes" if i in sampled else ""
        r["human_label"] = ""

    judged = sheet.with_name(sheet.stem + ("_dryrun" if dry_run else "_judged") + ".csv")
    write(judged, rows, list(rows[0]))
    if not dry_run:
        write(RESULTS, rows, ["query_id", "rank", "chunk_id", "doc", "page", "judge_label", "check_this"])
    print(f"\nJudged sheet (git-ignored): {judged}")
    if not dry_run:
        print(f"Labels without Gallup text (tracked): {RESULTS}")
    print(f"Rows for a person to check: {len(sampled)} (check_this = yes; fill human_label with 1 or 0)")
    if failed:
        print("Run again later for these queries: " + ", ".join(failed))


def score(judged: Path) -> None:
    rows = read(judged)
    labels = [r["judge_label"].strip() for r in rows]
    if any(v not in ("0", "1") for v in labels):
        sys.exit("Some rows have no judge label. Run the judge again before scoring.")
    checked = [r for r in rows if r.get("check_this") == "yes"]
    missing = [r for r in checked if r["human_label"].strip() not in ("0", "1")]
    if missing and len(missing) < len(checked):
        sys.exit(f"{len(missing)} checked rows still need human_label (1 or 0).")
    if missing:  # the team chose not to check the judge by hand: report the judge alone, as a limitation
        checked = []
    p3 = sum(v == "1" for v in labels) / len(labels)
    for kind, prefix in (("items", "Q"), ("chat", "C")):
        part = [r["judge_label"] == "1" for r in rows if r["query_id"].startswith(prefix)]
        if part:
            print(f"Precision@3, {kind}: {sum(part) / len(part):.2f} ({sum(part)}/{len(part)})")
    print(f"Precision@3, all (judge): {p3:.2f} (target {P3_TARGET})")
    if not checked:
        print(f"M-10 met: {'yes' if p3 >= P3_TARGET else 'no'} (judge only; not checked by a person: report as a limitation)")
        return
    agree = sum(r["judge_label"].strip() == r["human_label"].strip() for r in checked) / len(checked)
    print(f"Judge vs person on {len(checked)} checked rows: {agree:.0%} agree (target {AGREE_TARGET:.0%})")
    ok = p3 >= P3_TARGET and agree >= AGREE_TARGET
    print(f"M-10 met: {'yes' if ok else 'no'}"
          + ("" if agree >= AGREE_TARGET else " (the judge is not trusted: two people label every row instead)"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sheet", nargs="?", type=Path, help="data/eval/rag_relevance_<date>.csv")
    parser.add_argument("--dry-run", action="store_true", help="no model call: every label is 1")
    parser.add_argument("--score", type=Path, help="a judged sheet with human_label filled on the checked rows")
    args = parser.parse_args()
    if args.score:
        score(args.score)
    elif args.sheet:
        judge(args.sheet, args.dry_run)
    else:
        parser.print_help()
