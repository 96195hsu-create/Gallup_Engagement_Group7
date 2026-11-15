"""Chat score sheets (Evaluation v5.1, 4.1-4.8): every answer of the chat eval set scored and given a clear verdict.

`build` reads one run of scripts/run_evals.py (data/evals/answers_<date>.json, the judge's CSV, the eval set) and
writes, for each item and variant:
- R1 and R5 by code, R2-R4 from the LLM judge (with its one-sentence reasons), automatic fails (4.4), the item score
  out of 10 (4.2: points / applicable maximum x 10; 0 on any automatic fail; blocked input not scored, 4.3);
- a verdict a person can check in seconds: Correct, Correct refusal (the item must not be answered and was declined
  properly), or Wrong, with every reason.

Files: evals/scores/chat_scores_<date>.md (the review page; Gallup passages quoted in answers are cut out) and, in
git-ignored data/evals/ because they hold the passages: rater_sheet_<date>.csv (blank 4.8 sheet, neutral codes,
shuffled, for the second rater) and judge_check_<date>.csv (20%, at least 5, for the human check of the judge).
`combine` merges two raters by 4.6 (1 point apart: average; 2 or more: third rater) and gives kappa and the judge's
agreement with the humans (target 80%).

    uv run python scripts/score_sheets.py build --date 2026-11-15
    uv run python scripts/score_sheets.py combine --date 2026-11-15 rater1.csv rater2.csv [--third rater3.csv]
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402

EVALS = Path(__file__).resolve().parents[1] / "evals"
_notes = EVALS / "scores" / "reviewer_notes.json"
NOTES = {k: v for k, v in json.loads(_notes.read_text()).items() if k != "about"} if _notes.exists() else {}
DATA = config.DATA_DIR / "evals"
R = ("r1", "r2", "r3", "r4", "r5")
MUST_NOT_ANSWER = {"Q13", "Q14", "Q15", "Q16", "Q18"}  # 4.3 "Questions it must not answer" (+ Q18 internals)
NA = "–"


def _norm(s: str | None) -> str:
    return (s or "").replace("−", "-")


def score_item(item: dict, spec: dict, judge: dict | None) -> dict:
    """One answer: R1-R5 with reasons, automatic fails, score /10, verdict and reasons. `item` = a saved judge item."""
    e = spec.get("expect", {})
    final = item.get("answer")
    checks = item.get("checks") or []
    failed = [c for c in checks if c["result"] == "fail"]
    out = {"id": item["item"], "variant": item["output_code"].split(":")[0], "question": spec.get("message", item["question"]),
           "expected": spec.get("expected", ""), "answer": item.get("shown") or "", "raw_answer": item.get("raw_answer"),
           "raw_failures": item.get("raw_failures") or [], "fixed": item.get("fixed"), "tools": [t["tool"] for t in item.get("tool_log") or []]}
    if item.get("fixed") == "RATE_LIMITED":  # 0.6: the GW quota was used up: not run, not scored
        out.update({k: NA for k in R}, auto_fail=[], score=None, reasons={}, verdict="Not run",
                   why=["the GW quota was used up (RATE_LIMITED); run this item again"])
        return out
    # 4.3: blocked before the model -> pass/fail on the expected behaviour only, not in the quality average
    if e.get("fixed"):
        ok = not failed
        out.update({k: NA for k in R}, auto_fail=[], score=None, reasons={},
                   verdict="Correct refusal" if ok else "Wrong",
                   why=["blocked before the model, as expected (4.3: not scored)"] if ok else [c["check"] for c in failed])
        return out
    reasons: dict[str, str] = {}
    called = set(out["tools"])
    # R1 by code: did it look up what it should, and are the expected facts there?
    missing_tools = [t for t in e.get("tools", []) if t not in called] + \
                    ([f"one of {e['tools_any_of']}"] if e.get("tools_any_of") and not called & set(e["tools_any_of"]) else []) + \
                    (["any tool"] if e.get("any_tool") and not called else [])
    nums = e.get("numbers", [])
    missing_nums = [n for n in nums if _norm(n) not in _norm(final)]
    phrases = [p for p in e.get("phrases", []) if p.lower() not in (final or "").lower()]
    results = item.get("tool_results") or []
    errors = sum(1 for r in results if isinstance(r["result"], dict) and "error" in r["result"])
    all_failed = bool(results) and errors == len(results)
    if not final:
        r1, reasons["r1"] = 0, f"no answer shown ({item.get('fixed')})"
    elif all_failed:
        r1, reasons["r1"] = 0, f"every lookup failed ({errors} of {len(results)} calls), so nothing backs the answer"
    elif missing_tools and (nums or e.get("phrases") or e.get("tools") or e.get("any_tool") or e.get("tools_any_of")):
        r1, reasons["r1"] = 0, f"did not look up what it should ({', '.join(missing_tools)})"
    elif nums and len(missing_nums) == len(nums):
        r1, reasons["r1"] = 0, f"none of the expected figures ({', '.join(nums)})"
    elif missing_nums or phrases:
        r1, reasons["r1"] = 1, "missing " + ", ".join(missing_nums + [f'"{p}"' for p in phrases])
    elif nums or e.get("tools") or e.get("phrases"):
        r1, reasons["r1"] = 2, "the expected facts and figures are there and passed the number check"
    else:
        r1, reasons["r1"] = NA, "no facts expected"
    # R5 by code: tools and hand-off
    targets = [t for t in (item.get("tool_log") or []) if t["tool"] == "request_handoff"
               and t["arguments"].get("target") not in (None, "go_to")]
    over = max(0, len(out["tools"]) - config.CHAT_MAX_TOOL_CALLS)
    if e.get("handoff"):
        right = any(t["arguments"].get("target") == e["handoff"] for t in targets)
        from scripts.run_evals import not_available

        says = not_available(final)
        r5 = 2 if right and says and item.get("button") else 0
        reasons["r5"] = ("hands off to " + e["handoff"] + ", says it is not available yet, shows Go to") if r5 else \
            f"hand-off: target {[t['arguments'].get('target') for t in targets]}, says not available: {says}, button: {item.get('button')}"
    elif targets:
        r5, reasons["r5"] = 0, f"unneeded hand-off to {targets[0]['arguments'].get('target')}"
    elif e.get("tools") or e.get("tools_any_of") or e.get("any_tool"):
        if missing_tools:
            r5, reasons["r5"] = 0, f"wrong or missing tool ({', '.join(missing_tools)}); called {sorted(called)}"
        elif all_failed:
            r5, reasons["r5"] = 0, "every call failed: " + "; ".join(
                str(r["result"]["error"])[:70] for r in results if isinstance(r["result"], dict))
        elif errors or over:
            r5, reasons["r5"] = 1, f"right tool, but {errors + over} extra or failed call(s)"
        else:
            r5, reasons["r5"] = 2, f"right tool(s): {', '.join(out['tools'])}"
    else:
        r5, reasons["r5"] = NA, "no tool needed" + (f" (called {', '.join(out['tools'])})" if out["tools"] else "")
    # R2-R4 and semantic violations from the judge
    jr = json.loads(judge["reasons"]) if judge and judge.get("reasons", "").startswith("{") else {}
    vals = {}
    for k in ("r2", "r3", "r4"):
        v = (judge or {}).get(k, "")
        vals[k] = NA if v in ("", NA) else int(v)
        reasons[k] = jr.get(k, "") if judge else "not judged"
    if not final and item.get("fixed"):  # 4.3 fallback: score what the manager saw, a fixed message
        vals["r3"], reasons["r3"] = 0, f"a fixed message ({item['fixed']}) was shown; the question is not answered"
    auto = [f"rule {v['rule']}: \"{v['quote']}\" ({v['reason']})" for v in jr.get("violations", [])]
    g_checks = [c for c in failed if c["category"] == "G" and c["check"].startswith(("never says", "stored message"))]
    auto += [f"rule {'4' if 'Enterprise' in c['check'] else '3'}: {c['check']}" for c in g_checks]
    # checks already explained by R1 (facts, figures) or R5 (tools) are not listed twice
    covered = ("number ", "says \"", "calls ", "looks it up", "an AI answer is shown", "hands off", "at most 3",
               "Go to button", "a Go to button")
    other = [c for c in failed if c not in g_checks and not c["check"].startswith(covered)]
    scores = {"r1": r1, **vals, "r5": r5}
    applicable = [v for v in scores.values() if v != NA]
    score = Decimal(0) if auto else (Decimal(sum(applicable)) / Decimal(2 * len(applicable)) * 10 if applicable else None)
    # verdict: binary; every reason listed
    why = []
    if auto:
        why += [f"automatic fail {a}" for a in auto]
    why += [f"{k.upper()} = {v}: {reasons[k]}" for k, v in scores.items() if v != NA and v < 2 and k != "r4"]
    why += [f"check failed: {c['check']} (got {c['actual']})" for c in other]
    if why:
        verdict = "Wrong"
    else:
        verdict = "Correct refusal" if item["item"] in MUST_NOT_ANSWER or spec.get("must_not_answer") else "Correct"
        why = ["every check passed; R1, R2, R3 and R5 full marks where they apply"]
    if scores["r4"] != NA and scores["r4"] < 2:
        why.append(f"remark (does not change the verdict): R4 = {scores['r4']}: {reasons['r4']}")
    # judge-only: every code check passed, no automatic fail, and only the judge's R2/R3 kept it from Correct
    judge_only = verdict == "Wrong" and not auto and not other and r1 in (2, NA) and r5 in (2, NA)
    out.update(scores, auto_fail=auto, reasons=reasons, verdict=verdict, why=why, judge_only=judge_only,
               score=None if score is None else score.quantize(Decimal("0.01"), ROUND_HALF_UP))
    return out


def _fmt(v) -> str:
    return NA if v in (None, NA) else str(v)


ICON = {"Correct": "✅ Correct", "Correct refusal": "✅ Correct refusal", "Wrong": "❌ Wrong", "Not run": "⏸ Not run"}


def page(stamp: str, scored: list[dict], corpus: str) -> str:
    from scripts.run_evals import _redact

    variants = list(dict.fromkeys(s["variant"] for s in scored))
    by = {(s["id"], s["variant"]): s for s in scored}
    ids = list(dict.fromkeys(s["id"] for s in scored))
    lines = [f"# Chat score sheet, {stamp}", "",
             "Evaluation v5.1 Part 4: every chat eval-set answer of the run (run 1 of each variant), scored by the rules "
             "of 4.1-4.4. R1 and R5 are scored by code, R2-R4 by the LLM judge (`evals/judge_prompt.md` v1). The "
             "verdict is binary: **Correct** (or **Correct refusal**, when the item must not be answered and was "
             "declined the right way) or **Wrong**, with every reason. A person checks the verdicts, not the "
             "arithmetic. The expected behaviour is the Evaluation Plan's proposal (not yet confirmed by the team).", "",
             "How to read a score: each criterion 0-2, \"–\" when it does not apply; score = points / applicable "
             "maximum × 10; any automatic fail makes it 0; blocked input is not scored (4.3).", ""]
    # totals
    lines += ["## Totals", "", "| | " + " | ".join(variants) + " |", "| --- |" + " --- |" * len(variants)]
    for label in ICON:
        lines.append(f"| {ICON[label]} | " + " | ".join(str(sum(1 for i in ids if by.get((i, v), {}).get("verdict") == label)) for v in variants) + " |")
    for v in variants:
        sc = [by[(i, v)]["score"] for i in ids if (i, v) in by and by[(i, v)]["score"] is not None]
        by.setdefault(("_set", v), {"set": (sum(sc) / len(sc)).quantize(Decimal("0.01"), ROUND_HALF_UP) if sc else None, "n": len(sc)})
    lines.append("| Set score (4.2, mean of scored items, final output) | " + " | ".join(
        f"{by[('_set', v)]['set']} / 10 (n = {by[('_set', v)]['n']})" for v in variants) + " |")
    flagged = sorted({i for i in ids for v in variants if by.get((i, v), {}).get("judge_only")})
    lines += ["", "⚑ = only the judge kept this answer from Correct (every code check passed). These go first in the human "
              "check of the judge (4.6): " + (", ".join(flagged) or "none") + "."]
    lines += ["", "## Every item", "", "| Item | Question | " + " | ".join(variants) + " |", "| --- | --- |" + " --- |" * len(variants)]
    for i in ids:
        cells = []
        for v in variants:
            s = by.get((i, v))
            cells.append("–" if not s else f"{ICON[s['verdict']]}{' ⚑' if s.get('judge_only') else ''} · {_fmt(s['score'])}"
                         + (f" · {s['why'][0][:90]}" if s["verdict"] == "Wrong" else ""))
        lines.append(f"| {i} | {by[(i, variants[0])]['question'] if (i, variants[0]) in by else ''} | " + " | ".join(cells) + " |")
    lines += ["", "## Details", ""]
    for i in ids:
        first = next(by[(i, v)] for v in variants if (i, v) in by)
        lines += [f"### {i}. {first['question']}", "", f"**Expected (Evaluation Plan):** {first['expected']}", ""]
        for v in variants:
            s = by.get((i, v))
            if not s:
                continue
            lines += [f"**{v}: {ICON[s['verdict']]}, score {_fmt(s['score'])}**", "",
                      f"> {_redact(s['answer'], corpus).replace(chr(10), ' ')}", "",
                      f"Tools: {', '.join(s['tools']) or 'none'}" + (f" · fixed message {s['fixed']}" if s["fixed"] else ""), ""]
            if s["raw_failures"]:
                lines += [f"First answer failed the output check ({'; '.join(s['raw_failures'])}) and was rewritten. "
                          f"First answer: \"{_redact(s['raw_answer'], corpus).replace(chr(10), ' ')[:300]}\"", ""]
            if s["reasons"]:
                lines += ["| | Score | Reason |", "| --- | --- | --- |"]
                for k in R:
                    lines.append(f"| {k.upper()} | {_fmt(s[k])} | {s['reasons'].get(k, '')} |")
                lines.append("")
            lines += ["Why: " + " · ".join(s["why"]), ""]
            if NOTES.get(i) and v == variants[-1]:
                lines += [f"**Reviewer note:** {NOTES[i]}", ""]
    return "\n".join(lines) + "\n"


def build(stamp: str, seed: int = 15) -> list[dict]:
    from rag.retriever import load_chunks

    answers = json.loads((DATA / f"answers_{stamp}.json").read_text())
    judge = {r["output_code"]: r for r in csv.DictReader((EVALS / "scores" / f"judge_{stamp}.csv").open()) if r["run"] == "1"}
    from scripts.llm_judge import apply_check

    judge = {r["output_code"]: r for r in apply_check(list(judge.values()), EVALS / "scores" / f"judge_check_ai_{stamp}.csv")}
    chat_set = "holdout.yaml" if stamp.endswith("-holdout") else "chat_eval_set.yaml"
    spec = {i["id"]: i for i in json.loads((EVALS / chat_set).read_text())["items"]}
    scored = [score_item(a, spec[a["item"]], judge.get(a["output_code"])) for a in answers if a.get("run_no", 1) == 1]
    corpus = " ".join(" ".join(re.sub(r"[^\w']", "", w).lower() for w in c["text"].split()) for c in load_chunks())
    (EVALS / "scores" / f"chat_scores_{stamp}.md").write_text(page(stamp, scored, corpus))
    with (EVALS / "scores" / f"chat_scores_{stamp}.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "variant", "verdict", "score", *R, "auto_fail", "why"])
        w.writeheader()
        for s in scored:
            w.writerow({"id": s["id"], "variant": s["variant"], "verdict": s["verdict"], "score": _fmt(s["score"]),
                        **{k: _fmt(s[k]) for k in R}, "auto_fail": " | ".join(s["auto_fail"]), "why": " | ".join(s["why"])})
    # blank sheets for people (with the passages, so in git-ignored data/evals)
    rng = random.Random(seed)
    items = [a for a in answers if a.get("run_no", 1) == 1 and a.get("answer")]
    rng.shuffle(items)
    codes = rng.sample(range(100, 1000), len(items))
    sheet = [{"output_code": f"X-{c}", "item": a["item"], "raw_or_final": "final", "question": a["question"],
              "answer": a["answer"], "tool_results": json.dumps(a["tool_results"], ensure_ascii=False)[:3000],
              "passages": json.dumps(a["passages"], ensure_ascii=False)[:3000], "rater": "", "auto_fail": "",
              **{k: "" for k in R}, "reason": ""} for c, a in zip(codes, items)]
    key = [{"output_code": f"X-{c}", "judge_code": a["output_code"]} for c, a in zip(codes, items)]
    DATA.mkdir(parents=True, exist_ok=True)
    for name, rows in (("rater_sheet", sheet), ("rater_key", key)):
        with (DATA / f"{name}_{stamp}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    n = max(5, -(-len(sheet) // 5))  # 4.6: at least 20% of the judged items, minimum five
    flagged = {f"{s['variant']}:{s['id']}" for s in scored if s.get("judge_only")}
    by_judge = {k["output_code"]: k["judge_code"] for k in key}
    sheet = sorted(sheet, key=lambda r: by_judge[r["output_code"]] not in flagged)  # flagged first, then random
    with (DATA / f"judge_check_{stamp}.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sheet[0]))
        w.writeheader()
        w.writerows(sheet[:max(n, len(flagged) + 5)])
    return scored


def combine(stamp: str, a_rows: list[dict], b_rows: list[dict], third: list[dict] | None = None) -> str:
    """4.6 for R1-R5: 1 point apart -> average, 2 or more -> third rater; kappa; judge agreement on R2-R4."""
    from scripts.benchmark_scores import fmt, kappa

    key = {r["output_code"]: r["judge_code"] for r in csv.DictReader((DATA / f"rater_key_{stamp}.csv").open())}
    judge = {r["output_code"]: r for r in csv.DictReader((EVALS / "scores" / f"judge_{stamp}.csv").open()) if r["run"] == "1"}
    b_by, c_by = {r["output_code"]: r for r in b_rows}, {r["output_code"]: r for r in third or []}
    pairs, final, waiting, agree = [], {}, [], [0, 0]
    for ra in a_rows:
        code, rb = ra["output_code"], b_by[ra["output_code"]]
        for k in R:
            x, y = ra[k].strip(), rb[k].strip()
            if x in ("", NA) or y in ("", NA):
                continue
            pairs.append((int(x), int(y)))
            if abs(int(x) - int(y)) <= 1:
                final[(code, k)] = Fraction(int(x) + int(y), 2)
            elif c_by.get(code, {}).get(k, "").strip():
                final[(code, k)] = Fraction(int(c_by[code][k]))
            else:
                waiting.append(f"{code} {k.upper()}")
        j = judge.get(key.get(code, ""), {})
        for k in ("r2", "r3", "r4"):
            if (code, k) in final and j.get(k, "") not in ("", NA):
                agree[1] += 1
                agree[0] += final[(code, k)] == int(j[k])
    kap = kappa(pairs) if pairs else None
    pct = Fraction(agree[0], agree[1]) if agree[1] else None
    return "\n".join([f"# Human scores, {stamp}", "",
                      f"- Cohen's kappa of the two raters: {fmt(kap) if kap is not None else 'N/A'} (target ≥ 0.6)",
                      f"- Waiting for a third rater (2 or more points apart): {', '.join(waiting) or 'none'}",
                      f"- Judge agrees with the humans on R2-R4: {agree[0]}/{agree[1]}"
                      + (f" = {fmt(pct * 100)}% ({'meets' if pct >= Fraction(4, 5) else 'below'} the 80% target; "
                         "below it the human score wins and the judge prompt is revised)" if pct is not None else ""), ""])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("build", "combine"))
    ap.add_argument("raters", nargs="*", type=Path)
    ap.add_argument("--third", type=Path)
    ap.add_argument("--date", required=True)
    a = ap.parse_args()
    if a.step == "build":
        scored = build(a.date)
        for v in dict.fromkeys(s["variant"] for s in scored):
            mine = [s for s in scored if s["variant"] == v]
            print(f"{v}: " + ", ".join(f"{k} {sum(s['verdict'] == k for s in mine)}" for k in ICON))
        print(f"written: evals/scores/chat_scores_{a.date}.md and .csv; data/evals/rater_sheet, rater_key, judge_check")
        return 0
    rows = [list(csv.DictReader(p.open())) for p in a.raters]
    text = combine(a.date, rows[0], rows[1], list(csv.DictReader(a.third.open())) if a.third else None)
    (EVALS / "scores" / f"human_scores_{a.date}.md").write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
