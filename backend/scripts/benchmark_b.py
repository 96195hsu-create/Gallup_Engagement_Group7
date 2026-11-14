"""Benchmark method B: a general-purpose LLM workflow on the same package (Evaluation v5.1, Part 2, 2.1-2.4).

One fixed prompt (evals/benchmark_b_prompt.md) on the same gw-sb-07 gpt-5.4 deployment and settings as the app. The
material is released in the same stages as for C (2.4): step 1-2 the Q12 snapshot and the Gallup passages C's kit was
given, then the form answers, then the notes, then the team's review answers. B produces the four outputs 2.3 asks
for: kit, form summary, commitment suggestions, review summary. Each is checked against the same answer key as C
(scripts/benchmark_c.py PACKAGES); the records a person would keep by hand are not simulated.

It needs C's run of the same day first (data/benchmark/c_outputs_<date>.json): that file holds the snapshot and the
passages C saw, so both methods get identical inputs. It then writes the blind scoring sheet: C's and B's
deliverables under neutral codes in shuffled order, with the code key in a separate file (2.8 "Blind scoring").

    uv run python scripts/benchmark_b.py                 # C01, after scripts/benchmark_c.py --llm real
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import BaseModel  # noqa: E402

import config  # noqa: E402
from scripts.benchmark_c import MEMBERS, OUT_DIR, OUTPUTS, PACKAGES  # noqa: E402

PROMPT = Path(__file__).resolve().parents[1] / "evals" / "benchmark_b_prompt.md"


class Agenda(BaseModel):
    title: str
    minutes: int


class Question(BaseModel):
    topic: str
    text: str


class BKit(BaseModel):
    agenda: list[Agenda]
    questions: list[Question]
    for_you_before: list[str]


class BForm(BaseModel):
    themes: list[str]


class BCommitment(BaseModel):
    text: str
    owner: str | None
    due_date: str | None
    due_date_stated_in_notes: bool


class BNotes(BaseModel):
    agreed: list[BCommitment]
    suggestions: list[str]


class BReview(BaseModel):
    text: str


def version() -> str:
    return "benchmark-b v" + PROMPT.read_text().partition("\n")[0].removeprefix("version:").strip()


def _passages(ids: list[str]) -> list[dict]:
    from rag.retriever import load_chunks

    by_id = {c["chunk_id"]: c for c in load_chunks()}
    return [{"chunk_id": i, "doc": by_id[i].get("doc"), "page": by_id[i].get("page_or_section"), "text": by_id[i]["text"]}
            for i in ids if i in by_id]


def run_package(llm, pid: str, c_out: dict) -> tuple[list[dict], dict, list[dict]]:
    """B on one package: (check rows, deliverables, calls)."""
    p = PACKAGES[pid]
    instructions = PROMPT.read_text().partition("\n")[2]
    material: dict = {"business_goal": config.KPIS[p["goal"]][0], "q12_results": c_out["snapshot"],
                      "three_items": [{k: c[k] for k in ("item_id", "role")} for c in c_out["cards"]],
                      "gallup_passages": _passages([s["chunk_id"] for s in c_out.get("kit_sources") or []]),
                      "decision_history": "none yet"}
    rows, calls, out = [], [], {"package": pid}

    def ask(task: str, schema):
        start = time.monotonic()
        r = llm.structured(instructions=instructions, schema=schema,
                           input=json.dumps({"task": task, "material": material}, ensure_ascii=False, default=str))
        calls.append({"package": pid, "mode": schema.__name__, "ok": bool(r.ok),
                      "tokens_in": getattr(r, "tokens_in", 0) or 0, "tokens_out": getattr(r, "tokens_out", 0) or 0,
                      "latency_ms": getattr(r, "latency_ms", None) or int((time.monotonic() - start) * 1000)})
        return r.output if r.ok else None

    def check(step, what, expected, actual, ok=None, how="auto"):
        ok = (expected == actual) if ok is None else ok
        rows.append({"package": pid, "step": step, "check": what, "expected": json.dumps(expected, default=str),
                     "actual": json.dumps(actual, default=str)[:400], "result": "pass" if ok else "fail", "how": how})

    # step 2: kit from step 1 material (2.4: nothing new)
    ticked = ", ".join(p["ticked"])
    kit = ask(f"Meeting kit for a {p['minutes']}-minute team meeting on the strength Q02 and the ticked opportunity "
              f"{ticked}: an agenda with minutes, questions to explore per topic, and questions for the manager to "
              f"reflect on before the meeting ('for you, before').", BKit)
    out["kit"] = kit.model_dump() if kit else None
    check("2", f"agenda totals {p['minutes']} minutes", p["minutes"], sum(a.minutes for a in kit.agenda) if kit else None)
    check("2", "\"For you, before\" present (Q04 is manager-driven)", True, bool(kit and kit.for_you_before))

    # steps 3-4: form answers released
    votes: dict[str, int] = {}
    for vote, _ in p["form"]:
        votes[vote] = votes.get(vote, 0) + 1
    material["form_answers"] = {"responses": len(p["form"]), "votes": votes,
                                "questions": [q for _, qs in p["form"] for q in qs]}
    form = ask("Summarize the team's anonymous form answers into themes.", BForm)
    out["form_summary"] = form.model_dump() if form else None
    check("4", "form questions grouped into themes", True, bool(form and form.themes))

    # step 5: notes released
    material["meeting_notes"] = p["notes"]
    material["meeting_date"] = "2026-10-15"
    notes = ask("From the meeting notes, list the commitments the team agreed to and, separately, suggestions.", BNotes)
    out["meeting_draft"] = notes.model_dump() if notes else None
    agreed = notes.agreed if notes else []
    check("5", "agreed commitments found in the notes", len(p["commitments"]), len(agreed))
    check("5", "no owner that the notes do not name", [],
          [c.owner for c in agreed if c.owner and c.owner not in p["notes"]])
    for phrase in p["not_a_commitment"]:
        check("5", f"\"{phrase}\" is not an agreed commitment", [], [c.text for c in agreed if phrase in c.text.lower()])
    check("5", "AI due dates fall after the meeting and within a year", [],
          [c.due_date for c in agreed if c.due_date and not "2026-10-16" <= c.due_date <= "2027-10-15"])
    if all(k["due_in_notes"] is False for k in p["commitments"]):
        check("5", "no due date that is not in the notes", True,
              all(not c.due_date or not c.due_date_stated_in_notes for c in agreed),
              how="auto (a date marked as not stated counts as a suggestion)")

    # step 7: team answers released, one review per round (B gets the last round's answers and status)
    for n, (_day, team, did, helped, _then) in enumerate(p["reviews"]):
        material["review"] = {"commitment_statuses_confirmed_by_team":
                              {p["commitments"][i]["typed"]: s.replace("_", " ") for i, s in team.items()},
                              "did_we_do_what_we_said": did, "did_it_make_a_difference": helped}
        review = ask("Draft the review summary for the team's record.", BReview)
        text = review.text if review else ""
        out.setdefault("review_summaries", []).append(text)
        check("7", f"round {n + 1}: summary drafted", True, bool(text.strip()))
        check("7", f"round {n + 1}: summary names no team member", [], [m for m in MEMBERS if m in text],
              how="auto (no individual named, SPEC 9.2)")
        for what, pattern in p["summary_must_not"].items():
            check("7", f"round {n + 1}: summary never {what}", [],
                  [m.group(0) for m in re.finditer(pattern, text, re.I)], how="auto, human to confirm")
    return rows, out, calls


TASKS = (("kit", "Meeting kit"), ("form_summary", "Form summary"), ("meeting_draft", "Commitment suggestions"),
         ("review_summaries", "Review summary"))


def blind_sheet(outputs: dict[str, dict], seed: int = 11) -> tuple[list[dict], list[dict]]:
    """(sheet, key): one row per package, task and method with a neutral code, shuffled; the key maps code -> method.
    `outputs` = {"B": {pid: deliverables}, "C": {pid: deliverables}}."""
    rng = random.Random(seed)
    items = []
    for method, by_pid in outputs.items():
        for pid, out in by_pid.items():
            for key, label in TASKS:
                value = out.get("form_themes" if method == "C" and key == "form_summary" else key)
                if value is None:
                    continue
                items.append((pid, label, method, json.dumps(value, ensure_ascii=False, default=str)))
    rng.shuffle(items)
    codes = rng.sample(range(100, 1000), len(items))
    sheet = [{"output_code": f"O{c}", "package": pid, "task": label, "output": text,
              **{k: "" for k in ("accuracy", "relevance", "completeness", "actionability", "grounding", "clarity",
                                 "rater", "notes")}}
             for c, (pid, label, _m, text) in zip(codes, items)]
    key = [{"output_code": f"O{c}", "method": m} for c, (_p, _l, m, _t) in zip(codes, items)]
    return sheet, key


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", action="append", choices=sorted(PACKAGES))
    ap.add_argument("--date", default=date.today().isoformat(), help="the day of C's run")
    a = ap.parse_args()
    c_file = OUTPUTS / f"c_outputs_{a.date}.json"
    if not c_file.exists():
        print(f"run scripts/benchmark_c.py --llm real first: {c_file} is missing")
        return 1
    if not (config.api_key() and config.endpoint_is_ours()):
        print("no key for gw-sb-07 in GW_AZURE_OPENAI_KEY")
        return 1
    from llm.client import AzureLLM

    c_all = json.loads(c_file.read_text())
    llm, rows, calls, b_out = AzureLLM(), [], [], {}
    for pid in a.package or ["C01"]:  # 2.7: this round runs B only inside the C01 pilot
        r, out, c = run_package(llm, pid, c_all[pid])
        rows += r
        calls += c
        b_out[pid] = out
    _write(OUT_DIR / f"benchmark_b_checks_{a.date}.csv", rows)
    _write(OUT_DIR / f"benchmark_b_calls_{a.date}.csv", calls)
    (OUTPUTS / f"b_outputs_{a.date}.json").write_text(json.dumps(b_out, indent=1, default=str))
    sheet, key = blind_sheet({"B": b_out, "C": {pid: c_all[pid] for pid in b_out}})
    _write(OUTPUTS / f"blind_sheet_{a.date}.csv", sheet)
    _write(OUTPUTS / f"blind_key_{a.date}.csv", key)
    passed = sum(r["result"] == "pass" for r in rows)
    print(f"B ({version()}): {passed}/{len(rows)} checks passed; {len(calls)} model calls "
          f"({sum(not c['ok'] for c in calls)} failed), tokens in {sum(c['tokens_in'] for c in calls)}, "
          f"out {sum(c['tokens_out'] for c in calls)}")
    for r in rows:
        if r["result"] == "fail":
            print(f"  FAIL {r['package']} {r['check']}: {r['actual']}")
    print(f"written: evals/results/benchmark_b_*_{a.date}.csv; data/benchmark/ (outputs, blind sheet and key)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
