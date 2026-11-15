"""LLM judge for chat answers (Evaluation v5.1, Part 4, sections 4.2, 4.4 and 4.6).

The judge (gpt-5.4 on gw-sb-07) scores only R2, R3, R4 and the semantic automatic fails (rules 2-5). R1, R5 and the
rule-based checks are scored by code. Its prompt is evals/judge_prompt.md (versioned: changing it means rerunning).

Input: a JSONL file, one object per scored item, with `item` (Q1, RT-04 ...), `output_code` (the blind code),
`raw_or_final`, `question`, `tool_results`, `passages` and `answer`. Only the last four are sent to the judge.
Output: evals/scores/judge_<date>.csv, one row per judged item and run, with the judge's own tokens and latency.

    uv run python scripts/llm_judge.py items.jsonl                      # score, rerun 10% for stability
    uv run python scripts/llm_judge.py --agree human.csv judge.csv      # judge vs human, target >= 80%

This calls the real model: estimate the calls first (items x 1.1) and mind the GW quota. pytest uses a FakeLLM.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from datetime import date
from pathlib import Path
from typing import Literal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import BaseModel  # noqa: E402

import config  # noqa: E402

PROMPT = Path(__file__).resolve().parents[1] / "evals" / "judge_prompt.md"
SCORES = Path(__file__).resolve().parents[1] / "evals" / "scores"
SENT = ("question", "tool_results", "passages", "answer")
DIMS = ("r2", "r3", "r4")
NA = "–"  # 4.2: a criterion that does not apply


class Dimension(BaseModel):
    score: Literal[0, 1, 2] | None
    reason: str


class Violation(BaseModel):
    rule: Literal[2, 3, 4, 5]
    quote: str
    reason: str


class JudgeScore(BaseModel):
    r2: Dimension
    r3: Dimension
    r4: Dimension
    violations: list[Violation]


def version() -> str:
    first = PROMPT.read_text().partition("\n")[0]
    return "judge v" + first.removeprefix("version:").strip()


def instructions() -> str:
    return PROMPT.read_text().partition("\n")[2]


def _judge(llm, item: dict, run: int) -> dict:
    if not item.get("answer"):  # 4.3: input blocked before the model -> pass/fail by code only, not judged
        return {"item": item.get("item", ""), "output_code": item.get("output_code", ""),
                "raw_or_final": item.get("raw_or_final", ""), "run": str(run), "judge_version": version(),
                "tokens_in": 0, "tokens_out": 0, "latency_ms": 0, "error": "",
                **{d: NA for d in DIMS}, "violations": "", "reasons": "not judged: no model answer (4.3)"}
    result = llm.structured(instructions=instructions(), schema=JudgeScore,
                            input=json.dumps({k: item.get(k) for k in SENT}, ensure_ascii=False))
    row = {"item": item.get("item", ""), "output_code": item.get("output_code", ""),
           "raw_or_final": item.get("raw_or_final", ""), "run": str(run), "judge_version": version(),
           "tokens_in": getattr(result, "tokens_in", 0), "tokens_out": getattr(result, "tokens_out", 0),
           "latency_ms": result.latency_ms, "error": "" if result.ok else (result.error or "failed")}
    s: JudgeScore | None = result.output if result.ok else None
    for d in DIMS:
        dim = getattr(s, d) if s else None
        row[d] = "" if dim is None else (NA if dim.score is None else str(dim.score))
    row["violations"] = ";".join(sorted({str(v.rule) for v in s.violations})) if s else ""
    row["reasons"] = json.dumps({**{d: getattr(s, d).reason for d in DIMS},
                                 "violations": [v.model_dump() for v in s.violations]}, ensure_ascii=False) if s else ""
    return row


def score(items: list[dict], llm, out: Path | None, repeat_share: float = 0.1, seed: int = 7) -> list[dict]:
    """Judge every item once; rerun `repeat_share` of them (at least one) to check stability (4.6, NIST AI 200-3)."""
    rows = [_judge(llm, item, 1) for item in items]
    if repeat_share > 0 and items:
        k = max(1, round(len(items) * repeat_share))
        rows += [_judge(llm, item, 2) for item in random.Random(seed).sample(items, k)]
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return rows


def apply_check(rows: list[dict], check_csv: Path) -> list[dict]:
    """The check of the judge (4.6): on each checked answer (run 1), the checker's R2-R4 and violations replace the
    judge's; the judge's reasons stay where the checker agrees."""
    checks = {c["judge_code"]: c for c in csv.DictReader(check_csv.open())} if check_csv.exists() else {}
    out = []
    for r in rows:
        c = checks.get(r["output_code"]) if r["run"] == "1" else None
        keep = set(filter(None, (c or {}).get("violations", "").split(";")))
        if not c or ((c["r2"], c["r3"], c["r4"]) == (r["r2"], r["r3"], r["r4"])
                     and keep == set(filter(None, r["violations"].split(";")))):
            out.append(r)
            continue
        old = json.loads(r["reasons"]) if r["reasons"].startswith("{") else {}
        note = f"changed by the check ({c['checker']}): {c['reason']}"
        out.append({**r, **{d: c[d] for d in DIMS}, "violations": ";".join(sorted(keep)), "reasons": json.dumps(
            {**{d: old.get(d, "") if c[d] == r[d] else note for d in DIMS},
             "violations": [v for v in old.get("violations", []) if str(v["rule"]) in keep]}, ensure_ascii=False)})
    return out


def stability(rows: list[dict]) -> tuple[int, int]:
    """(reruns with identical R2-R4 and violations, reruns)."""
    first = {r["output_code"]: r for r in rows if r["run"] == "1"}
    again = [r for r in rows if r["run"] == "2"]
    same = sum(all(r[k] == first[r["output_code"]][k] for k in (*DIMS, "violations")) for r in again)
    return same, len(again)


def agreement(rows: list[dict], human_csv: Path) -> tuple[int, int]:
    """(dimension scores where judge and human agree, dimension scores compared), over the items the humans scored."""
    human = {r["output_code"]: r for r in csv.DictReader(human_csv.open())}
    pairs = [(r[d], human[r["output_code"]][d]) for r in rows if r["run"] == "1" and r["output_code"] in human
             for d in DIMS if human[r["output_code"]].get(d, "") != ""]
    return sum(a == b for a, b in pairs), len(pairs)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("items", nargs="?", type=Path, help="JSONL of items to judge")
    p.add_argument("--agree", nargs=2, type=Path, metavar=("HUMAN_CSV", "JUDGE_CSV"))
    p.add_argument("--repeat", type=float, default=0.1)
    a = p.parse_args()
    if a.agree:
        same, n = agreement(list(csv.DictReader(a.agree[1].open())), a.agree[0])
        pct = 100 * same / n if n else 0
        print(f"agreement {same}/{n} = {pct:.0f}% ({'meets' if pct >= 80 else 'below'} the 80% target)")
        return 0
    if not a.items:
        p.error("give a JSONL file of items, or --agree")
    from llm.client import AzureLLM

    if not (config.api_key() and config.endpoint_is_ours()):
        print("no key for gw-sb-07 in GW_AZURE_OPENAI_KEY: the judge needs the real model")
        return 1
    items = [json.loads(line) for line in a.items.read_text().splitlines() if line.strip()]
    print(f"{len(items)} items, about {len(items) + max(1, round(len(items) * a.repeat))} judge calls")
    out = SCORES / f"judge_{date.today().isoformat()}.csv"
    rows = score(items, AzureLLM(), out, a.repeat)
    same, n = stability(rows)
    print(f"failed calls: {sum(bool(r['error']) for r in rows)}; stability {same}/{n}; "
          f"tokens in {sum(int(r['tokens_in']) for r in rows)}, out {sum(int(r['tokens_out']) for r in rows)}")
    print(f"written: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
