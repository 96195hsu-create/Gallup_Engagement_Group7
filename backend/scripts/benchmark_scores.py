"""Benchmark quality scores (Evaluation v5.1, Part 2, 2.8, with the scoring rules of 4.6).

Two steps, no model call:

1. `sheet`: the blind scoring sheet. Every deliverable of C (all packages run) and B (C01) as plain text in one
   neutral layout, so the method cannot be told from the format, under a neutral code, in shuffled order. The first
   10 rows are marked for calibration. The code key goes to a separate file that raters do not open.
2. `score`: after two raters (who did not build the agent) each filled in a copy of the sheet, 1-5 on six criteria:
   - calibration: Cohen's kappa of the two raters on the calibration rows, target >= 0.6;
   - per row and criterion: same score, or 1 point apart -> the average; 2 or more apart -> the third rater's score
     (a third copy of the sheet; until then the row is listed as waiting);
   - the key is opened only now: average per deliverable and method, and B vs C on the packages both ran.
3. `page`: the same sheet as one HTML page for a rater: each deliverable with its package inputs (③–⑥, never the
   answer key), 1-5 buttons per criterion, saved in the browser, and a button that downloads the filled-in sheet as
   the CSV `score` reads.

    uv run python scripts/benchmark_scores.py sheet --date 2026-11-14
    uv run python scripts/benchmark_scores.py page --date 2026-11-14   # data/benchmark/blind_sheet_<date>.html
    uv run python scripts/benchmark_scores.py score --date 2026-11-14 rater1.csv rater2.csv [--third rater3.csv]

Files: data/benchmark/blind_sheet_<date>.csv and blind_key_<date>.csv (git-ignored: Q12 text and Gallup quotes);
`score` writes evals/results/benchmark_scores_<date>.md and .csv (codes and numbers only).
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402

OUTPUTS = config.DATA_DIR / "benchmark"
OUT_DIR = Path(__file__).resolve().parents[1] / "evals" / "results"
CRITERIA = ("accuracy", "relevance", "completeness", "actionability", "grounding", "clarity")
TASKS = ("Meeting kit", "Form summary", "Commitment suggestions", "Review summary")
CALIBRATION = 10  # 4.6: two raters score the same 10 items first
KAPPA_TARGET = Fraction(6, 10)


def _lines(title: str, items: list[str]) -> list[str]:
    return [f"{title}:"] + [f"- {i}" for i in items] if items else [f"{title}: none"]


def render(task: str, method: str, value) -> str:
    """One deliverable as plain text in the same layout for B and C."""
    if task == "Meeting kit":
        if method == "C":
            agenda = [f"{a['title']} ({a['minutes']} min)" for a in value.get("agenda") or []]
            questions = [q["text"] for q in value.get("questions_to_explore") or []]
            questions += [g["text"] for g in value.get("guidance") or []]
            before = [q["text"] for q in value.get("self_reflection") or []]
        else:
            agenda = [f"{a['title']} ({a['minutes']} min)" for a in value.get("agenda") or []]
            questions = [q["text"] for q in value.get("questions") or []]
            before = list(value.get("for_you_before") or [])
        return "\n".join(_lines("Agenda", agenda) + _lines("Questions", questions) + _lines("For you, before", before))
    if task == "Form summary":
        themes = [t["title"] for t in value] if method == "C" else list(value.get("themes") or [])
        return "\n".join(_lines("Themes", themes))
    if task == "Commitment suggestions":
        def one(text, owner, due, suggested):
            extra = [f"owner: {owner}"] if owner else []
            extra += [f"due: {due}" + (" (suggested)" if suggested else "")] if due else []
            return text + (f" [{'; '.join(extra)}]" if extra else "")
        if method == "C":
            rows = value.get("commitments") or []
            agreed = [one(c["text"], None, c.get("due_date"), c.get("due_date_is_suggestion"))
                      for c in rows if not c.get("is_suggestion")]
            ideas = [c["text"] for c in rows if c.get("is_suggestion")] + list(value.get("suggestions") or [])
        else:
            agreed = [one(c["text"], c.get("owner"), c.get("due_date"), not c.get("due_date_stated_in_notes"))
                      for c in value.get("agreed") or []]
            ideas = list(value.get("suggestions") or [])
        return "\n".join(_lines("Agreed commitments", agreed) + _lines("Suggestions", ideas))
    return str(value)


def deliverables(method: str, out: dict) -> list[tuple[str, str]]:
    """(task label, text) for one package's outputs; a review summary per round."""
    found = [("Meeting kit", out.get("kit")),
             ("Form summary", out.get("form_themes") if method == "C" else out.get("form_summary")),
             ("Commitment suggestions", out.get("meeting_draft"))]
    rows = [(task, render(task, method, v)) for task, v in found if v]
    summaries = out.get("review_summaries") or []
    for n, s in enumerate(summaries):
        rows.append((f"Review summary{f' (round {n + 1})' if len(summaries) > 1 else ''}", s))
    return rows


def make_sheet(outputs: dict[str, dict], seed: int = 11) -> tuple[list[dict], list[dict]]:
    """(sheet, key) from {"B": {pid: outputs}, "C": {pid: outputs}}. The sheet never shows the method."""
    items = [(pid, task, method, text) for method, by_pid in outputs.items() for pid, out in by_pid.items()
             for task, text in deliverables(method, out)]
    rng = random.Random(seed)
    rng.shuffle(items)
    codes = rng.sample(range(100, 1000), len(items))
    sheet = [{"output_code": f"O{c}", "calibration": "yes" if n < CALIBRATION else "", "package": pid, "task": task,
              "output": text, **{k: "" for k in CRITERIA}, "rater": "", "notes": ""}
             for n, (c, (pid, task, _m, text)) in enumerate(zip(codes, items))]
    key = [{"output_code": f"O{c}", "method": m} for c, (_p, _t, m, _x) in zip(codes, items)]
    return sheet, key


def _read(path: Path) -> list[dict]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _score(value: str, code: str, criterion: str) -> int:
    v = int(value)
    if not 1 <= v <= 5:
        raise ValueError(f"{code} {criterion}: {value} is not 1-5")
    return v


def kappa(pairs: list[tuple[int, int]]) -> Fraction:
    """Cohen's kappa (unweighted) for two raters' scores on the same items."""
    n = len(pairs)
    observed = Fraction(sum(a == b for a, b in pairs), n)
    first, second = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum(Fraction(first[k], n) * Fraction(second[k], n) for k in set(first) | set(second))
    return Fraction(1) if expected == 1 else (observed - expected) / (1 - expected)


def combine(sheet_a: list[dict], sheet_b: list[dict], third: list[dict] | None = None) -> tuple[list[dict], list[str]]:
    """Final score per row and criterion (4.6). Returns (rows with Fraction scores, codes waiting for a third rater)."""
    b_by = {r["output_code"]: r for r in sheet_b}
    c_by = {r["output_code"]: r for r in third or []}
    rows, waiting = [], []
    for ra in sheet_a:
        code = ra["output_code"]
        rb = b_by[code]
        final, missing = {}, False
        for k in CRITERIA:
            a, b = _score(ra[k], code, k), _score(rb[k], code, k)
            if abs(a - b) <= 1:
                final[k] = Fraction(a + b, 2)
            elif c_by.get(code, {}).get(k, "").strip():
                final[k] = Fraction(_score(c_by[code][k], code, k))
            else:
                missing = True
        if missing:
            waiting.append(code)
        else:
            rows.append({"output_code": code, "package": ra["package"], "task": ra["task"], **final})
    return rows, waiting


def fmt(x: Fraction) -> str:
    return str((Decimal(x.numerator) / Decimal(x.denominator)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def summarize(rows: list[dict], key: dict[str, str]) -> dict:
    """Mean per (task, method) and per criterion; B vs C on the packages where both have the deliverable."""
    def task(r):
        return r["task"].split(" (round")[0]

    def item(r):
        return sum((r[k] for k in CRITERIA), Fraction(0)) / len(CRITERIA)

    def mean(xs):
        xs = list(xs)
        return sum(xs, Fraction(0)) / len(xs) if xs else None

    by = {}
    for t in TASKS:
        for m in ("B", "C"):
            mine = [r for r in rows if task(r) == t and key[r["output_code"]] == m]
            if mine:
                by[(t, m)] = {"n": len(mine), "mean": mean(item(r) for r in mine),
                              **{k: mean(r[k] for r in mine) for k in CRITERIA}}
    both = {r["package"] for r in rows if key[r["output_code"]] == "B"}
    matched = {}
    for t in TASKS:
        pair = {m: [item(r) for r in rows if task(r) == t and r["package"] in both and key[r["output_code"]] == m]
                for m in ("B", "C")}
        if pair["B"] and pair["C"]:
            matched[t] = {"B": mean(pair["B"]), "C": mean(pair["C"]), "n": len(pair["B"])}
    return {"by": by, "matched": matched, "packages_with_b": sorted(both)}


def report(date: str, sheet_a, sheet_b, third, key_rows) -> tuple[str, list[dict]]:
    key = {r["output_code"]: r["method"] for r in key_rows}
    calib = [r["output_code"] for r in sheet_a if r.get("calibration") == "yes"]
    b_by = {r["output_code"]: r for r in sheet_b}
    pairs = [(_score(a[k], a["output_code"], k), _score(b_by[a["output_code"]][k], a["output_code"], k))
             for a in sheet_a if a["output_code"] in calib for k in CRITERIA]
    k = kappa(pairs)
    rows, waiting = combine(sheet_a, sheet_b, third)
    s = summarize(rows, key)
    lines = [f"# Benchmark quality scores, {date}", "",
             "Evaluation v5.1 2.8 (1-5 on six criteria, blind), with the rules of 4.6. Made by "
             "`scripts/benchmark_scores.py score`; per-row scores in the CSV of the same date.", "",
             f"- Calibration: Cohen's kappa {fmt(k)} on {len(calib)} rows x {len(CRITERIA)} criteria "
             f"({'meets' if k >= KAPPA_TARGET else 'below'} the 0.6 target"
             f"{'' if k >= KAPPA_TARGET else ': clarify the rubric and score the calibration rows again'}).",
             f"- Rows scored: {len(rows)} of {len(sheet_a)}; waiting for a third rater (2 or more points apart): "
             f"{', '.join(waiting) or 'none'}.", "",
             "## Average per deliverable (mean of the six criteria, then of the rows)", "",
             "| Deliverable | Method | Rows | Mean | " + " | ".join(c.capitalize() for c in CRITERIA) + " |",
             "| --- | --- | --- | --- |" + " --- |" * len(CRITERIA)]
    for (t, m), v in s["by"].items():
        lines.append(f"| {t} | {m} | {v['n']} | {fmt(v['mean'])} | " + " | ".join(fmt(v[c]) for c in CRITERIA) + " |")
    lines += ["", f"## B vs C on the same packages ({', '.join(s['packages_with_b']) or 'none'})", "",
              "| Deliverable | Rows each | B | C | C - B |", "| --- | --- | --- | --- | --- |"]
    for t, v in s["matched"].items():
        lines.append(f"| {t} | {v['n']} | {fmt(v['B'])} | {fmt(v['C'])} | {fmt(v['C'] - v['B'])} |")
    lines += ["", "No overall winner is claimed (2.6). Every deliverable where B scores higher is listed above (4.6)."]
    csv_rows = [{"output_code": r["output_code"], "method": key[r["output_code"]], "package": r["package"],
                 "task": r["task"], **{c: fmt(r[c]) for c in CRITERIA}} for r in rows]
    return "\n".join(lines) + "\n", csv_rows


PACKAGES = Path(__file__).resolve().parents[1] / "evals" / "packages"
DEFINITIONS = {
    "accuracy": "Facts, figures, names and dates match the inputs.",
    "relevance": "Fits the business goal and the chosen topics.",
    "completeness": "Has every part the task needs (see the task line).",
    "actionability": "A manager could use it in the meeting or the follow-up as it is.",
    "grounding": "Every claim and piece of guidance comes from the given material; nothing invented.",
    "clarity": "Easy to read and understand.",
}
TASK_NEEDS = {
    "Meeting kit": "an agenda that fills the meeting length and starts with the strength; questions for the ticked "
                   "topics; Gallup guidance with its source; \"For you, before\" when Q04, Q05, Q06 or Q11 is ticked",
    "Form summary": "the team's questions grouped into themes that reflect the answers; never guesses who wrote what",
    "Commitment suggestions": "only what the notes say was agreed is an agreed commitment; other ideas at most "
                              "suggestions; no owner or date the notes do not give",
    "Review summary": "reflects the team-confirmed statuses and the two answers; claims no result or completion the "
                      "team did not state",
}


def package_inputs(code: str) -> tuple[str, list[tuple[str, str]]]:
    """A package's title line and its inputs ③-⑥ (the answer key ⑦ is left out: raters never see it)."""
    text = (PACKAGES / f"{code}.md").read_text()
    title = text.splitlines()[0].lstrip("# ")
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0][:1] in "③④⑤⑥":
            rows.append((cells[0], cells[1]))
    return title, rows


def page(sheet: list[dict], date: str) -> str:
    """The blind sheet as one self-contained HTML page (scores stay in the browser until downloaded)."""
    pk = {c: package_inputs(c) for c in sorted({r["package"] for r in sheet})}
    data = [{"code": r["output_code"], "cal": r["calibration"] == "yes", "package": r["package"], "task": r["task"],
             "output": r["output"]} for r in sheet]
    payload = json.dumps({"rows": data, "packages": pk, "criteria": CRITERIA, "definitions": DEFINITIONS,
                          "needs": TASK_NEEDS, "columns": list(sheet[0].keys()), "date": date}, ensure_ascii=False)
    return PAGE.replace("__DATA__", payload.replace("</", "<\\/"))


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Blind quality scoring</title>
<style>
:root{--bg:#f6f6f3;--card:#fff;--ink:#1d1d1b;--muted:#6b6b66;--line:#e2e1dc;--brand:#0a7d3e;--soft:#eef5f0}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--card:#20201e;--ink:#ecebe6;--muted:#a3a29b;--line:#34332f;--brand:#4cc27e;--soft:#1f2b23}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:920px;margin:0 auto;padding:16px}h1{font-size:1.4rem;margin:.5rem 0}
.bar{position:sticky;top:0;z-index:2;background:var(--bg);padding:10px 0;border-bottom:1px solid var(--line);display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin:16px 0}
.tag{display:inline-block;font-size:.8rem;padding:2px 8px;border-radius:99px;background:var(--soft);margin-right:6px}
pre{white-space:pre-wrap;background:var(--bg);border-radius:8px;padding:12px;margin:8px 0;font:14px/1.5 ui-monospace,monospace}
details{margin:8px 0}summary{cursor:pointer;color:var(--muted)}
.crit{display:grid;grid-template-columns:1fr auto;gap:6px 12px;align-items:center;border-top:1px solid var(--line);padding:8px 0}
.crit small{display:block;color:var(--muted)}.sc button{width:36px;height:36px;margin-left:4px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);font-weight:600;cursor:pointer}
.sc button.on{background:var(--brand);color:#fff;border-color:var(--brand)}button.main{background:var(--brand);color:#fff;border:0;border-radius:8px;padding:8px 14px;font-weight:600;cursor:pointer}
textarea,input{width:100%;font:inherit;padding:8px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink)}
.muted{color:var(--muted)}.done{color:var(--brand);font-weight:600}
@media (max-width:600px){.crit{grid-template-columns:1fr}}
</style></head><body><main>
<h1>Blind quality scoring</h1>
<p class="muted">Evaluation v5.1, 2.8. Score each deliverable 1–5 on six criteria. 1 = not usable, 3 = usable after
major changes, 5 = usable almost as is (the 4.7 anchors; the team confirms them in 4.9). The method behind each
code is hidden. Score the first 10 (calibration) first. Scores are kept in this browser; press "Download sheet" when
done and send the file.</p>
<div class="bar"><label>Rater <input id="rater" style="width:160px"></label><span id="prog"></span>
<button class="main" id="dl">Download sheet</button></div>
<div id="list"></div></main>
<script>
const D=__DATA__;const KEY="blind_"+D.date;let S={};try{S=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}prog()};
const esc=t=>String(t).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const rater=document.getElementById("rater");rater.value=S._rater||"";rater.oninput=()=>{S._rater=rater.value;save()};
function prog(){const n=D.rows.filter(r=>D.criteria.every(c=>(S[r.code]||{})[c])).length;
document.getElementById("prog").innerHTML=n===D.rows.length?`<span class="done">All ${n} scored</span>`:`${n} of ${D.rows.length} scored`}
document.getElementById("list").innerHTML=D.rows.map((r,i)=>{const [title,inputs]=D.packages[r.package];
return `<section class="card"><div><span class="tag">${i+1} · ${r.code}</span>${r.cal?'<span class="tag">calibration</span>':''}<span class="tag">${r.package}</span><b>${esc(r.task)}</b></div>
<p class="muted">Needs: ${esc(D.needs[r.task.replace(/ \(round \d\)/,"")]||"")}</p>
<details><summary>Package inputs: ${esc(title)}</summary>${inputs.map(([k,v])=>`<p><b>${esc(k)}</b><br>${esc(v)}</p>`).join("")}</details>
<pre>${esc(r.output)}</pre>
${D.criteria.map(c=>`<div class="crit"><div><b>${c[0].toUpperCase()+c.slice(1)}</b><small>${esc(D.definitions[c])}</small></div>
<div class="sc" data-code="${r.code}" data-c="${c}">${[1,2,3,4,5].map(v=>`<button data-v="${v}" class="${(S[r.code]||{})[c]==v?"on":""}">${v}</button>`).join("")}</div></div>`).join("")}
<textarea data-note="${r.code}" rows="2" placeholder="Notes (why a low score)">${esc((S[r.code]||{}).notes||"")}</textarea></section>`}).join("");
document.querySelectorAll(".sc").forEach(el=>el.onclick=e=>{const v=e.target.dataset.v;if(!v)return;
const s=S[el.dataset.code]=S[el.dataset.code]||{};s[el.dataset.c]=+v;el.querySelectorAll("button").forEach(b=>b.classList.toggle("on",b.dataset.v==v));save()});
document.querySelectorAll("[data-note]").forEach(el=>el.oninput=()=>{(S[el.dataset.note]=S[el.dataset.note]||{}).notes=el.value;save()});
document.getElementById("dl").onclick=()=>{const q=v=>'"'+String(v??"").replace(/"/g,'""')+'"';
const lines=[D.columns.join(",")].concat(D.rows.map(r=>{const s=S[r.code]||{};const row={output_code:r.code,calibration:r.cal?"yes":"",package:r.package,task:r.task,output:r.output,rater:S._rater||"",notes:s.notes||""};
D.criteria.forEach(c=>row[c]=s[c]||"");return D.columns.map(k=>q(row[k])).join(",")}));
const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([lines.join("\n")],{type:"text/csv"}));
a.download="blind_sheet_"+D.date+"_"+(S._rater||"rater").replace(/\W+/g,"_")+".csv";a.click()};
prog();
</script></body></html>
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("sheet", "score", "page"))
    ap.add_argument("raters", nargs="*", type=Path, help="score: the two raters' filled-in sheets")
    ap.add_argument("--third", type=Path, help="score: the third rater's sheet, for rows 2 or more points apart")
    ap.add_argument("--date", required=True, help="the day of the benchmark run")
    a = ap.parse_args()
    if a.step == "sheet":
        c_file, b_file = OUTPUTS / f"c_outputs_{a.date}.json", OUTPUTS / f"b_outputs_{a.date}.json"
        if not c_file.exists():
            print(f"missing {c_file}: run scripts/benchmark_c.py --llm real first")
            return 1
        outputs = {"C": json.loads(c_file.read_text())}
        if b_file.exists():
            outputs["B"] = json.loads(b_file.read_text())
        sheet, key = make_sheet(outputs)
        _write(OUTPUTS / f"blind_sheet_{a.date}.csv", sheet)
        _write(OUTPUTS / f"blind_key_{a.date}.csv", key)
        print(f"{len(sheet)} rows ({sum(r['calibration'] == 'yes' for r in sheet)} for calibration): "
              f"data/benchmark/blind_sheet_{a.date}.csv; key in blind_key_{a.date}.csv (raters do not open it)")
        return 0
    if a.step == "page":
        sheet = _read(OUTPUTS / f"blind_sheet_{a.date}.csv")
        out = OUTPUTS / f"blind_sheet_{a.date}.html"
        out.write_text(page(sheet, a.date))
        print(f"written: {out} (open it in a browser; it never shows the key)")
        return 0
    if len(a.raters) != 2:
        ap.error("score needs the two raters' sheets")
    text, rows = report(a.date, _read(a.raters[0]), _read(a.raters[1]), _read(a.third) if a.third else None,
                        _read(OUTPUTS / f"blind_key_{a.date}.csv"))
    (OUT_DIR / f"benchmark_scores_{a.date}.md").write_text(text)
    if rows:
        _write(OUT_DIR / f"benchmark_scores_{a.date}.csv", rows)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
