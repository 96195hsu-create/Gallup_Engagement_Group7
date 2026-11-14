"""Ranking rule sensitivity (Evaluation v5.1, section 3.3). Code only: no model, no writes to the databases.

For every team and survey whose results are shown, the three picks are recomputed under 3 rank methods x 3 percentile
methods (9 variants) and compared with the baseline (R0 average + P0 "at or below", the app's own rule).
Reads data/app.db and data/agent.db read-only. Writes evals/results/ranking_sensitivity_<date>.csv and prints a summary.

    uv run python scripts/ranking_sensitivity.py
"""

from __future__ import annotations

import csv
import sqlite3
import sys
from collections import Counter, defaultdict
from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from core import clock  # noqa: E402
from core.results import surveys, team_results  # noqa: E402
from tools.ranking import rank_items  # noqa: E402
from tools.stats import ItemStat  # noqa: E402

RANK_METHODS = {"R0": "average", "R1": "min", "R2": "dense"}
PCT_METHODS = ("P0", "P1", "P2")
MIN_PEERS = 10
MIN_ELIGIBLE = 3
OUT_DIR = Path(__file__).resolve().parents[1] / "evals" / "results"
SHOWN_TEAMS = ("Support Center - Evening", "Customer Success")

Picks = tuple[str | None, tuple[str, ...]]


def percentile(x: Decimal, peers: list[Decimal], method: str) -> int | None:
    """P0 count(<= x), P1 count(< x), P2 count(< x) + 0.5 count(= x); / n x 100, ROUND_HALF_UP, clamp 1-99."""
    if len(peers) < MIN_PEERS:
        return None
    below = sum(1 for p in peers if p < x)
    equal = sum(1 for p in peers if p == x)
    count = {"P0": Decimal(below + equal), "P1": Decimal(below), "P2": below + Decimal(equal) / 2}[method]
    share = (count * 100 / Decimal(len(peers))).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return max(1, min(99, int(share)))


def picks(items: list[ItemStat], method: str = "average") -> Picks:
    r = rank_items(items, "x", method)  # type: ignore[arg-type]
    return (r.strength.item_id if r.strength else None, tuple(p.item_id for p in r.opportunities))


def compare(base: Picks, other: Picks) -> str:
    if other[0] != base[0]:
        return "strength_changed"
    if set(other[1]) != set(base[1]):
        return "opportunity_set_changed"
    return "order_swap_only" if other[1] != base[1] else "unchanged"


def _ro(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _cause(rows: dict[str, tuple], base: Picks, other: Picks) -> str:
    """The items that moved in or out, with their (mean rank, percentile rank, combined) under this variant."""
    moved = sorted({base[0], *base[1]} ^ {other[0], *other[1]} - {None}) or sorted({*base[1]})
    return "; ".join(f"{i} r_mean {rows[i][0]} r_pct {rows[i][1]} combined {rows[i][2]}" for i in moved if i in rows)


def run(today: str | None = None, out_dir: Path = OUT_DIR) -> dict:
    app, agent = _ro(config.APP_DB), _ro(config.AGENT_DB)
    names = dict(app.execute("SELECT team_id, team_name FROM teams").fetchall())
    stored: dict[tuple[str, int], dict] = defaultdict(lambda: {"strength": None, "opportunity": set()})
    for t, y, i, role in agent.execute("SELECT team_id, year, item_id, picked_this_cycle FROM item_scores "
                                       "WHERE picked_this_cycle IS NOT NULL"):
        if role == "strength":
            stored[(t, y)]["strength"] = i
        else:
            stored[(t, y)]["opportunity"].add(i)

    rows, baseline_mismatches, percentile_mismatches = [], [], []
    tally: dict[str, Counter] = defaultdict(Counter)
    team_years = 0
    for s in surveys(app):
        shown = {t: r for t in names if not (r := team_results(app, t, s["survey_id"])).hidden}
        # peers: the means of every shown team for this survey and item (same peers as the build, SPEC 4.5)
        peers = {i: [r.items[i].mean for r in shown.values() if r.items[i].mean is not None] for i in config.Q12_IDS}
        for team_id, res in sorted(shown.items()):
            eligible = [res.items[i] for i in config.Q12_IDS
                        if res.items[i].mean is not None and res.items[i].percentile is not None]
            if len(eligible) < MIN_ELIGIBLE:
                continue
            team_years += 1
            for x in eligible:
                if percentile(x.mean, peers[x.item_id], "P0") != x.percentile:
                    percentile_mismatches.append((team_id, s["year"], x.item_id))
            base = picks(eligible)
            st = stored.get((team_id, s["year"]))
            if not st or st["strength"] != base[0] or st["opportunity"] != set(base[1]):
                baseline_mismatches.append((team_id, s["year"], base, st))
            for r_key, r_method in RANK_METHODS.items():
                for p_key in PCT_METHODS:
                    variant = f"{r_key}+{p_key}"
                    items = [replace(x, percentile=percentile(x.mean, peers[x.item_id], p_key)) for x in eligible]
                    ranking = rank_items(items, s["survey_id"], r_method)  # type: ignore[arg-type]
                    got = picks(items, r_method)
                    outcome = compare(base, got)
                    tally[variant][outcome] += 1
                    tally[variant]["strength_any"] += got[0] != base[0]  # counted on its own as well
                    tally[variant]["opportunities_any"] += set(got[1]) != set(base[1])
                    detail = {r.item_id: (r.r_mean, r.r_pct, r.combined) for r in ranking.rows}
                    rows.append({"variant": variant, "team_id": team_id, "team_name": names[team_id],
                                 "year": s["year"], "strength": got[0], "opportunities": " ".join(got[1]),
                                 "baseline_strength": base[0], "baseline_opportunities": " ".join(base[1]),
                                 "outcome": outcome,
                                 "cause": "" if outcome == "unchanged" else _cause(detail, base, got)})

    date = today or clock.today().isoformat()
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"ranking_sensitivity_{date}.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["variant"])
        w.writeheader()
        w.writerows(rows)
    return {"team_years": team_years, "tally": tally, "rows": rows, "out": out,
            "baseline_mismatches": baseline_mismatches, "percentile_mismatches": percentile_mismatches}


def _course_case() -> list[tuple[str, Picks]]:
    import pandas as pd

    df = pd.read_csv(Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "case_scorecard.csv", dtype=str)
    items = [ItemStat(r.item_id, Decimal(r.mean), Decimal(r.prev_mean), int(r.percentile), 0) for r in df.itertuples()]
    return [(k, picks(items, m)) for k, m in RANK_METHODS.items()]


def main() -> int:
    if not (config.APP_DB.exists() and config.AGENT_DB.exists()):
        print("missing data/app.db or data/agent.db: run `uv run python pipeline/build_app_db.py` first")
        return 1
    r = run()
    lines = [f"# Ranking rule sensitivity, {r['out'].stem.rsplit('_', 1)[1]}", "",
             "Evaluation v5.1, 3.3. Report only, no threshold. Rows per team-year and variant: "
             f"`{r['out'].name}`.", "",
             f"- Team-years (shown, at least {MIN_ELIGIBLE} eligible items): {r['team_years']}",
             f"- Baseline R0+P0 reproduces the stored picks: "
             f"{'yes, 100%' if not r['baseline_mismatches'] else r['baseline_mismatches']}",
             f"- P0 reproduces the stored percentiles: "
             f"{'yes, 100%' if not r['percentile_mismatches'] else len(r['percentile_mismatches'])}", "",
             "R0 average, R1 min, R2 dense ranks; P0 at or below, P1 strictly below, P2 midpoint percentiles. "
             "The four outcome columns add up to the team-years (a changed strength is counted there once); the last "
             "two count each change on its own.", "",
             "| variant | unchanged | strength changed | opportunity set changed | order swap only "
             "| strength changed (any) | opportunity set changed (any) |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for v in sorted(r["tally"]):
        c = r["tally"][v]
        lines.append(f"| {v} | {c['unchanged']} | {c['strength_changed']} | {c['opportunity_set_changed']} | "
                     f"{c['order_swap_only']} | {c['strength_any']} | {c['opportunities_any']} |")
    latest = max(row["year"] for row in r["rows"])
    lines += ["", f"## Support Center - Evening and Customer Success, {latest}", "",
              "| team | variant | strength | opportunities | outcome |", "| --- | --- | --- | --- | --- |"]
    lines += [f"| {row['team_name']} | {row['variant']} | {row['strength']} | {row['opportunities']} | {row['outcome']} |"
              for row in r["rows"] if row["team_name"] in SHOWN_TEAMS and row["year"] == latest]
    lines += ["", "## Course case (SPEC 13.1)", "", "| rank method | strength | opportunities |", "| --- | --- | --- |"]
    lines += [f"| {k} {RANK_METHODS[k]} | {p[0]} | {' '.join(p[1])} |" for k, p in _course_case()]
    summary = r["out"].with_name(r["out"].stem + "_summary.md")
    summary.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwritten: {r['out'].name} and {summary.name} in evals/results/")
    return 0 if not r["baseline_mismatches"] else 2


if __name__ == "__main__":
    sys.exit(main())
