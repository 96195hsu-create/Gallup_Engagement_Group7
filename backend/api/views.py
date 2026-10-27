"""Read-only payloads for the web UI. Every number is computed and formatted here by code
(SPEC 2.5); the frontend only displays strings. MIN_N is applied per survey year."""

from __future__ import annotations

import json
import re
import sqlite3
from decimal import ROUND_HALF_UP, Decimal

import config
from core import clock
from core.messages import msg
from core.results import current_survey_id, surveys, team_results
from core.state_machine import active_cycle, current_goal, current_ranking, kpi_available
from tools.ranking import RankingResult
from tools.stats import change, fmt_change, fmt_kpi, fmt_mean, fmt_percentile, fmt_rank, percentile_band


def _pct(part: int, whole: int) -> str | None:
    """Integer percent, ROUND_HALF_UP (SPEC 2.5)."""
    if not whole:
        return None
    return f"{(Decimal(100 * part) / Decimal(whole)).quantize(Decimal(1), rounding=ROUND_HALF_UP)}%"


def _band(p: int | None) -> str | None:
    return percentile_band(p) if p is not None else None


def team_list(con: sqlite3.Connection) -> list[dict]:
    return [dict(r) for r in con.execute(
        "SELECT team_id, team_name, department AS department_name, department_type FROM teams ORDER BY team_id")]


def items_meta(con: sqlite3.Connection) -> dict[str, dict]:
    return {r["item_id"]: dict(r) for r in con.execute(
        "SELECT item_id, short_name AS item_label, text AS item_text, level, manager_driven FROM items")}


def results_survey(con: sqlite3.Connection, team_id: str) -> tuple[str | None, bool]:
    """SPEC 4.9: the cycle's ranking survey if a ranking exists, otherwise the current survey."""
    cycle = active_cycle(con, team_id)
    ranking = current_ranking(con, cycle["cycle_id"])
    current = current_survey_id(con, clock.today().isoformat())
    if ranking:
        return ranking["survey_id"], current != ranking["survey_id"]
    return current, False


def state(con: sqlite3.Connection, team_id: str) -> dict:
    cycle = active_cycle(con, team_id)
    goal = current_goal(con, cycle["cycle_id"])
    team = con.execute("SELECT team_id, team_name, department AS department_name, department_type, region, headcount, "
                       "? AS manager_name FROM teams WHERE team_id=?", (config.DEMO_MANAGER, team_id)).fetchone()
    survey_id, newer = results_survey(con, team_id)
    n, eligible = (con.execute("SELECT n_respondents, n_eligible FROM team_survey WHERE team_id=? AND survey_id=?",
                               (team_id, survey_id)).fetchone() or (0, 0))
    return {
        "team": dict(team),
        "demo_today": clock.today().isoformat(),
        "cycle": {"cycle_id": cycle["cycle_id"], "cycle_number": cycle["cycle_number"], "step": cycle["step"],
                  "next_review_date": cycle["next_review_date"]},
        "goal": None if goal is None else {
            "metric_id": goal["metric_id"], "label": config.KPIS[goal["metric_id"]][0],
            "baseline": fmt_kpi(goal["metric_id"], Decimal(goal["baseline_value"])) if goal["baseline_value"] else None,
            "baseline_period": goal["baseline_year"] and str(goal["baseline_year"]), "set_on": goal["set_on"]},
        "survey": {"survey_id": survey_id, "n": n, "eligible": eligible},
        "new_survey_notice": msg("NEW_SURVEY_NOTICE") if newer else None,
        # SPEC v1.7 6.4: {year} = the current survey's year + 1 ("Next value: 2027 survey"); never an estimate
        "next_value": msg("NEXT_VALUE", year=str(int(survey_id[:4]) + 1)) if survey_id else None,
        # SPEC v1.7 2.2: all eight metrics; ones this team has no baseline value for are grey and can't be chosen
        "metrics": [{"metric_id": k, "label": v[0], "better": v[1], "available": (ok := kpi_available(con, team_id, k)),
                     "note": None if ok else msg("KPI_NOT_AVAILABLE")} for k, v in config.KPIS.items()],
    }


def results(con: sqlite3.Connection, team_id: str) -> dict:
    survey_id, _ = results_survey(con, team_id)
    r = team_results(con, team_id, survey_id)
    base = {"survey_id": survey_id, "n": r.n_respondents, "eligible": r.eligible_count,
            "response_rate": _pct(r.n_respondents, r.eligible_count),
            "synthetic_benchmark_note": msg("SYNTHETIC_BENCHMARK_NOTE"), "levels_note": msg("LEVELS_NOTE")}
    if r.hidden:
        return {**base, "hidden": True, "hidden_message": msg("RESULTS_HIDDEN")}

    meta = items_meta(con)
    cycle = active_cycle(con, team_id)
    ranking_row = current_ranking(con, cycle["cycle_id"])
    ranking = RankingResult.model_validate_json(ranking_row["json"]) if ranking_row else None
    rank_by_item = {row.item_id: row for row in ranking.rows} if ranking else {}

    def item_payload(item_id: str) -> dict:
        s = r.items[item_id]
        rk = rank_by_item.get(item_id)
        return {"item_id": item_id, "label": meta[item_id]["item_label"], "text": meta[item_id]["item_text"],
                "level": meta[item_id]["level"], "manager_driven": bool(meta[item_id]["manager_driven"]),
                "mean": fmt_mean(s.mean), "prev_mean": fmt_mean(s.prev_mean) if s.prev_mean is not None else None,
                "change": fmt_change(change(s.mean, s.prev_mean)), "percentile": s.percentile,
                "percentile_text": fmt_percentile(s.percentile), "band": _band(s.percentile), "n": s.n,
                "decline": item_id in r.declines,
                "rank_mean": fmt_rank(rk.r_mean) if rk else None, "rank_pct": fmt_rank(rk.r_pct) if rk else None,
                "combined": fmt_rank(rk.combined) if rk else None}

    cards, explanation = [], None
    if ranking:
        draft = con.execute("SELECT json, source FROM drafts WHERE cycle_id=? AND kind='cards' ORDER BY version DESC "
                            "LIMIT 1", (cycle["cycle_id"],)).fetchone()
        texts = {c["item_id"]: c for c in json.loads(draft["json"])["cards"]} if draft else {}
        picks = ([("strength", ranking.strength)] if ranking.strength else []) + [
            ("opportunity", p) for p in ranking.opportunities]
        from tools.placeholders import fill_placeholders, placeholder_values
        values = placeholder_values(r)
        for role, p in picks:
            card = texts.get(p.item_id, {})
            cards.append({**item_payload(p.item_id), "role": role, "decided_by": p.decided_by, "tied_with": p.tied_with,
                          "why": fill_placeholders(card.get("why") or msg("CARD_FALLBACK"), values),
                          "goal_context": fill_placeholders(card["goal_context"], values) if card.get("goal_context") else None,
                          "why_source": draft["source"] if draft else "fallback"})
        # SPEC 6.6 / 7.2: the model's one explanation of the rule, shown as AI draft under "Why these three?";
        # None in the fallback (CARD_FALLBACK only)
        expl = (json.loads(draft["json"]).get("explanation") or {}).get("text") if draft else None
        explanation = fill_placeholders(expl, values) if expl else None

    ov = r.overall
    return {**base, "hidden": False,
            "overall": {"mean": fmt_mean(ov.mean), "prev_mean": fmt_mean(ov.prev_mean) if ov.prev_mean else None,
                        "change": fmt_change(change(ov.mean, ov.prev_mean)), "percentile": ov.percentile,
                        "percentile_text": fmt_percentile(ov.percentile), "band": _band(ov.percentile)},
            "cards": cards, "explanation": explanation,
            "items": [item_payload(i) for i in config.ITEM_IDS],
            "levels": [{"level": l.level, "name": l.name, "question": l.question, "items": l.items,
                        "mean": fmt_mean(l.mean), "prev_mean": fmt_mean(l.prev_mean) if l.prev_mean else None,
                        "change": fmt_change(l.change), "lowest_item": l.lowest_percentile_item} for l in r.levels]}


def scores(con: sqlite3.Connection, team_id: str) -> dict:
    """Score record: every survey year for this team; below-threshold years hidden."""
    meta = items_meta(con)
    years = []
    for s in surveys(con):
        if s["date"] > clock.today().isoformat():
            continue
        r = team_results(con, team_id, s["survey_id"])
        years.append({"survey_id": s["survey_id"], "n": r.n_respondents, "eligible": r.eligible_count,
                      "hidden": r.hidden,
                      "response_rate": _pct(r.n_respondents, r.eligible_count),
                      "overall": None if r.hidden else fmt_mean(r.overall.mean),
                      "overall_change": None if r.hidden else fmt_change(change(r.overall.mean, r.overall.prev_mean)),
                      "overall_percentile": None if r.hidden else r.overall.percentile,
                      "overall_percentile_text": None if r.hidden else fmt_percentile(r.overall.percentile),
                      "overall_band": None if r.hidden else _band(r.overall.percentile),
                      "items": {} if r.hidden else {
                          i: {"mean": fmt_mean(x.mean), "change": fmt_change(change(x.mean, x.prev_mean)),
                              "decline": i in r.declines, "percentile": x.percentile,
                              "percentile_text": fmt_percentile(x.percentile), "band": _band(x.percentile)}
                          for i, x in r.items.items()},
                      "levels": {} if r.hidden else {l.level: fmt_mean(l.mean) for l in r.levels}})
    kpis = []
    for metric_id, (label, better, _) in config.KPIS.items():
        rows = con.execute("SELECT s.survey_id AS period_id, v.value FROM kpi_values v JOIN business_years b USING (year) "
                           "JOIN surveys s USING (year) WHERE v.team_id=? AND v.metric_id=? AND b.available_on <= ? "
                           "ORDER BY v.year", (team_id, metric_id, clock.today().isoformat())).fetchall()
        if rows:
            vals = [Decimal(x["value"]) for x in rows]
            kpis.append({"metric_id": metric_id, "label": label, "better": better,
                         "values": [{"period_id": x["period_id"], "value": fmt_kpi(metric_id, v), "raw": str(v),
                                     **(_kpi_change(metric_id, v, vals[i - 1]) if i else {"change": None, "verdict": None})}
                                    for i, (x, v) in enumerate(zip(rows, vals))]})
    return {"items": [{"item_id": i, "label": meta[i]["item_label"], "level": meta[i]["level"]} for i in config.ITEM_IDS],
            "years": years, "kpis": kpis, "evidence_note": msg("EVIDENCE_NOTE"), "hidden_message": msg("RESULTS_HIDDEN")}


def _kpi_change(metric_id: str, value: Decimal, prev: Decimal) -> dict:
    """Change since the previous period, in display units ("pts" for rates), and whether it is better.
    Business results have no decline threshold (SPEC), so the verdict is only better / worse / same."""
    _, better, display = config.KPIS[metric_id]
    delta = (value - prev) * (100 if display == "pct1" else 1)
    step = Decimal("0.01") if display == "dec2" else Decimal("0.1")
    r = delta.quantize(step, rounding=ROUND_HALF_UP)
    unit = " pts" if display == "pct1" else ""
    text = f"{Decimal(0).quantize(step)}{unit}" if r == 0 else f"+{r}{unit}" if r > 0 else f"−{abs(r)}{unit}"
    verdict = "same" if r == 0 else "better" if (r < 0) == (better == "lower") else "worse"
    return {"change": text, "verdict": verdict}


# Dataset decision text: "2025-Annual results: Q07 (…) was one of the items where the team was furthest below the
# organization average (team 3.08 vs organization 3.47, from 53 responses). …"
_REASON = re.compile(r"^(\d{4})-Annual results: .*furthest below the organization average "
                     r"\(team (\d+\.\d+) vs organization (\d+\.\d+), from (\d+) responses\)")


def _reason(summary: str | None) -> dict | None:
    """The comparison in a decision's summary as display strings, with the gap computed here (Decimal),
    so the UI never computes it. None when the summary has another wording."""
    m = _REASON.match(summary or "")
    if not m:
        return None
    team, org = Decimal(m[2]), Decimal(m[3])
    return {"survey": m[1], "team": m[2], "org": m[3], "gap": fmt_change(team - org), "n": int(m[4])}


def history(con: sqlite3.Connection, team_id: str) -> dict:
    """Decision History: this app's confirmed records plus the dataset's earlier actions (shown as text)."""
    past = [{"decision_id": a["action_id"], "decision_date": a["decided_on"], "issue_focus": a["item_id"],
             "summary": a["situation"], "intervention": a["what_was_done"], "outcome_assessment": a["outcome_assessment"],
             "notes": a["notes"], "reason": _reason(a["situation"]),
             "action": None if a["status"] is None else {"action_title": a["what_was_done"], "owner": a["owner_role"],
                                                         "status": a["status"], "due_date": a["due_date"]},
             "followups": [{"followup_date": f["date"], "outcome_status": f["outcome_label"],
                            "qualitative_feedback": f["note"]} for f in json.loads(a["follow_ups_json"])]}
            for a in con.execute("SELECT * FROM earlier_actions WHERE team_id=? ORDER BY decided_on DESC", (team_id,))]
    cycles = [dict(c) for c in con.execute("SELECT * FROM cycles WHERE team_id=? ORDER BY cycle_id DESC", (team_id,))]
    for c in cycles:
        c["goals"] = [{**dict(g), "label": config.KPIS[g["metric_id"]][0]} for g in con.execute(
            "SELECT * FROM goals WHERE cycle_id=? ORDER BY goal_id", (c["cycle_id"],))]
        c["records"] = [dict(x) for x in con.execute("SELECT record_id, kind, version, confirmed_on, replaced_by "
                                                     "FROM records WHERE cycle_id=? ORDER BY record_id", (c["cycle_id"],))]
    return {"cycles": cycles, "past_decisions": past}
