"""Read-only payloads for the web UI. Every number is computed and formatted here by code
(SPEC 2.5); the frontend only displays strings. MIN_N is applied per survey year."""

from __future__ import annotations

import json
import re
import sqlite3
from decimal import ROUND_HALF_UP, Decimal

import config
from core.attention import attention
from core import clock
from core.messages import msg, unavailable
from core.results import current_survey_id, surveys, team_results
from core import later_updates, team_input
from core.cycle_names import label as cycle_label
from core.state_machine import (active_cycle, active_cycles, current_goal, current_ranking, kpi_available, kpi_changes,
                                stage, suggested_goal)
from tools.ranking import RankingResult
from tools.stats import change, fmt_change, fmt_kpi, fmt_mean, fmt_percentile, fmt_rank, percentile_band
from tools.stats import kpi_change as _kpi_change  # moved to tools.stats (task 06): core code uses it too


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


def _stale(con: sqlite3.Connection, cycle: sqlite3.Row) -> list[dict]:
    """Work an earlier change has overtaken (SPEC 3.2 needs_review): which step shows it, and the fixed notice."""
    cid, at = cycle["cycle_id"], stage(cycle)
    kit = _draft(con, cid, "kit")
    found = []
    if kit and kit["needs_review"]:
        found.append((2, "the conversation kit"))
    if at <= 3 and cycle["reopened_from"] is None:
        invite, form = team_input.invite_row(con, cid), team_input.form_row(con, cid)
        if kit and invite and json.loads(invite["message"]).get("kit_minutes", kit["minutes"]) != kit["minutes"]:
            found.append((3, "the invitation (the kit's meeting length changed)"))
        if kit and form and set(json.loads(form["votes_json"] or "{}")) - set(kit["ticked_items"]):
            found.append((4, "the team's form (the kit's topics changed)"))
        if (draft := _draft(con, cid, "meeting_draft")) and draft["needs_review"]:
            found.append((5, "the meeting draft"))
    if at == 5 and (draft := _draft(con, cid, "review_draft", cycle["review_round"])) and draft["needs_review"]:
        found.append((7, "the review summary"))
    return [{"screen": screen, "text": msg("REVIEW_DRAFTS_NOTICE", draft_list=name)} for screen, name in found]


def state(con: sqlite3.Connection, team_id: str) -> dict:
    cycle = active_cycle(con, team_id)
    goal = current_goal(con, cycle["cycle_id"])
    team = con.execute("SELECT team_id, team_name, department AS department_name, department_type, region, headcount, "
                       "? AS manager_name FROM teams WHERE team_id=?", (config.DEMO_MANAGER, team_id)).fetchone()
    survey_id, newer = results_survey(con, team_id)
    n, eligible = (con.execute("SELECT n_respondents, n_eligible FROM team_survey WHERE team_id=? AND survey_id=?",
                               (team_id, survey_id)).fetchone() or (0, 0))
    changes, hint = kpi_changes(con, team_id), suggested_goal(con, team_id)
    return {
        "team": dict(team),
        "demo_today": clock.today().isoformat(),
        "cycle": {"cycle_id": cycle["cycle_id"], "cycle_number": cycle["cycle_number"], "step": cycle["step"],
                  "label": cycle_label(con, cycle), "name": cycle["name"],
                  # the flow rules' one scale (state_machine.stage); reopened_from: the stage Cancel returns to
                  "stage": stage(cycle), "reopened_from": cycle["reopened_from"],
                  "next_review_date": cycle["next_review_date"],
                  # optional steps 3 and 4 (SPEC 15.2): done once the invitation is sent / the form is opened
                  "invite_sent_on": (i := team_input.invite_row(con, cycle["cycle_id"])) and i["sent_on"],
                  "form_opened_on": (f := team_input.form_row(con, cycle["cycle_id"])) and f["opened_on"]},
        # SPEC 15.1: every active cycle with its stage, for the switcher and the Dashboard list
        "cycles": [{"cycle_id": c["cycle_id"], "cycle_number": c["cycle_number"], "label": cycle_label(con, c),
                    "stage": stage(c), "selected": c["cycle_id"] == cycle["cycle_id"],
                    "focus_items": json.loads(c["focus_item_ids_json"] or "[]"), "next_review_date": c["next_review_date"]}
                   for c in active_cycles(con, team_id)],
        "max_active_cycles": config.MAX_ACTIVE_CYCLES,
        "stale": _stale(con, cycle),
        # what waits for the manager now (core/attention.py): Home, the sidebar and the tab title
        "attention": attention(con, cycle),
        "last_closed": (c := con.execute("SELECT * FROM cycles WHERE team_id=? AND status='closed' "
                                         "AND deleted_on IS NULL ORDER BY cycle_id DESC LIMIT 1", (team_id,)).fetchone())
                       and {"cycle_number": c["cycle_number"], "closed_on": c["closed_on"], "label": cycle_label(con, c)},
        "goal": None if goal is None else {
            "metric_id": goal["metric_id"], "label": config.KPIS[goal["metric_id"]][0],
            "baseline": fmt_kpi(goal["metric_id"], Decimal(goal["baseline_value"])) if goal["baseline_value"] else None,
            "baseline_period": goal["baseline_year"] and str(goal["baseline_year"]), "set_on": goal["set_on"]},
        "survey": {"survey_id": survey_id, "n": n, "eligible": eligible},
        "new_survey_notice": msg("NEW_SURVEY_NOTICE") if newer else None,
        # SPEC v1.7 6.4: {year} = the current survey's year + 1 ("Next value: 2027 survey"); never an estimate
        "next_value": msg("NEXT_VALUE", year=str(int(survey_id[:4]) + 1)) if survey_id else None,
        # step 1 default (2026-11-16): the KPI that got worse the most, pre-selected; only until a goal is set
        "suggested_goal": None if goal is not None else hint,
        # SPEC v1.7 2.2: all eight metrics; ones this team has no baseline value for are grey and can't be chosen
        # change from last year and the suggested one, shown in the goal list (user request 2026-12-06)
        "metrics": [{"metric_id": k, "label": v[0], "better": v[1], "available": (ok := kpi_available(con, team_id, k)),
                     "note": None if ok else msg("KPI_NOT_AVAILABLE"),
                     "change": (c := changes.get(k)) and c["change"], "verdict": c and c["verdict"],
                     "suggested": k == (hint or {}).get("metric_id")}
                    for k, v in config.KPIS.items()],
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

    cards, explanation, cards_error = [], None, None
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
        # why the explanations are the template: the reason kept with the draft (RATE_LIMITED shows its own message)
        cards_error = (json.loads(draft["json"]).get("model_error") or "MODEL_UNAVAILABLE") if draft and draft["source"] != "model" else None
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
            "cards_notice": unavailable(cards_error) if cards_error else None,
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
    # Decision History needs cycle context, not operational reminder/owner settings.
    cycles = [dict(c) for c in con.execute(
        "SELECT cycle_id,team_id,cycle_number,name,focus_item_ids_json,step,status,close_reason,started_on,closed_on,"
        "next_review_date FROM cycles WHERE team_id=? AND deleted_on IS NULL ORDER BY cycle_id DESC", (team_id,)
    )]
    later, moving = later_updates.latest(con), later_updates.brought(con)
    for c in cycles:
        c["label"] = cycle_label(con, c)
        del c["focus_item_ids_json"]
        c["goals"] = [{**dict(g), "label": config.KPIS[g["metric_id"]][0]} for g in con.execute(
            "SELECT * FROM goals WHERE cycle_id=? ORDER BY goal_id", (c["cycle_id"],))]
        rows = [dict(x) for x in con.execute("SELECT record_id, kind, version, json, confirmed_on, replaced_by "
                                             "FROM records WHERE cycle_id=? ORDER BY record_id", (c["cycle_id"],))]
        c["records"] = [{k: r[k] for k in ("record_id", "kind", "version", "confirmed_on", "replaced_by")} for r in rows]
        meeting = next((json.loads(r["json"]) for r in reversed(rows) if r["kind"] == "meeting"), None)
        review = next((json.loads(r["json"]) for r in reversed(rows) if r["kind"] == "review"), None)
        decision = next((json.loads(r["json"]) for r in reversed(rows) if r["kind"] == "decision"), None)
        commitments = [dict(r) for r in con.execute("SELECT commitment_id,item_id,text,name,done_when,due_date,progress,status,answers_quote FROM commitments WHERE cycle_id=? AND retired=0 ORDER BY commitment_id", (c["cycle_id"],))]
        # Action tracking (ENV-01): the status the team confirmed at the review, once this round's review is confirmed
        # (and for a closed cycle that had one); otherwise step 6's live status. A carried-over commitment moves to
        # the cycle that brought it, so it is counted once.
        reviewed = (c["status"] != "active" or c["step"] == 5) and any(r["kind"] == "review" and r["replaced_by"] is None for r in rows)
        for x in commitments:
            x["tracked"] = x["status"] if reviewed else x["progress"]
        c["tracked_as"] = "at_review" if reviewed else "live"
        # what happened after the cycle was finished (core/later_updates.py): the record's own status stays as at_close
        if c["status"] == "closed":
            for x in commitments:
                x["at_close"] = x["tracked"]
                if x["commitment_id"] in later:
                    x["tracked"], x["updated_on"] = later[x["commitment_id"]]["status"], later[x["commitment_id"]]["on"]
                x["can_update"] = x["commitment_id"] not in moving
        c["meeting"] = None if meeting is None else {k: meeting.get(k) for k in ("meeting_date", "focus_items", "key_points", "quotes", "first_review_date", "questions")}
        c["commitments"] = commitments
        c["review"] = None if review is None else {k: review.get(k) for k in ("held_date", "answer_did_we_do_it", "answer_did_it_help", "summary_text", "evidence", "statuses", "agreed")}
        c["decision"] = decision
    return {"cycles": cycles, "past_decisions": past}


def _draft(con: sqlite3.Connection, cycle_id: int, kind: str, review_round: int | None = None) -> dict | None:
    row = con.execute("SELECT json,source,needs_review FROM drafts WHERE cycle_id=? AND kind=? AND review_round IS ? ORDER BY version DESC LIMIT 1",
                      (cycle_id, kind, review_round)).fetchone()
    return None if not row else {**json.loads(row["json"]), "source": row["source"], "needs_review": bool(row["needs_review"])}


def meeting(con: sqlite3.Connection, team_id: str) -> dict:
    cycle = active_cycle(con, team_id)
    draft = _draft(con, cycle["cycle_id"], "meeting_draft")
    extraction = (draft or {}).get("extraction") or {}
    if extraction.get("possible_names"):  # a draft saved before the cleaner list (2026-11-17) shows the clean one too
        from agents.plan_followup import clean_possible_names
        extraction["possible_names"] = clean_possible_names(extraction["possible_names"], draft.get("notes") or "")
    return {"draft": draft, "cycle_items": _linked_items(con, cycle),
            "action_ideas": _draft(con, cycle["cycle_id"], "action_ideas"),
            "action_names": _draft(con, cycle["cycle_id"], "action_names"),
            "plan_check_text": _draft(con, cycle["cycle_id"], "plan_check_text"),
            "members": __import__("core.team_members", fromlist=["members"]).members(con, team_id),
            "next_review_date": cycle["next_review_date"],
            "question_list": __import__("core.question_list", fromlist=["x"]).current(con, cycle)}


def kit(con: sqlite3.Connection, team_id: str) -> dict:
    """Step 2 (SPEC 6.6): the current kit draft, this cycle's items with their role, and the meeting length options."""
    cycle = active_cycle(con, team_id)
    items = _linked_items(con, cycle)
    for n, item in enumerate(items):
        item["role"] = "strength" if n == 0 else "opportunity"
    from core import question_list
    return {"draft": _draft(con, cycle["cycle_id"], "kit"), "cycle_items": items,
            "question_list": question_list.current(con, cycle),
            "minutes_options": list(config.KIT_MINUTES_OPTIONS),
            "default_minutes": config.KIT_DEFAULT_MINUTES}


def _linked_items(con, cycle) -> list[dict]:
    ids = json.loads(cycle["linked_items_json"])
    if not ids:
        return []
    rows = {r["item_id"]: dict(r) for r in con.execute("SELECT item_id,short_name FROM items WHERE item_id IN (%s)" % ",".join("?" * len(ids)), ids)}
    return [rows[i] for i in ids if i in rows]


def track(con: sqlite3.Connection, team_id: str) -> dict:
    cycle = active_cycle(con, team_id)
    commitments = [dict(r) for r in con.execute("SELECT c.commitment_id,c.item_id,c.text,c.name,c.done_when,c.due_date,c.progress,c.status,m.display_name AS owner FROM commitments c LEFT JOIN team_members m ON c.owner_member_id=m.member_id WHERE c.cycle_id=? AND c.retired=0 ORDER BY c.commitment_id", (cycle["cycle_id"],))]
    reminders = []
    done = sum(c["status"] == "done" for c in commitments)
    for r in con.execute("SELECT r.*,c.text FROM reminders r LEFT JOIN commitments c USING(commitment_id) WHERE r.cycle_id=? ORDER BY scheduled_on,reminder_id", (cycle["cycle_id"],)):
        if r["kind"] == "monday_summary":
            text = msg("MONDAY_SUMMARY", done=str(done), count=str(len(commitments)), date=cycle["next_review_date"] or "—")
        elif r["kind"] == "overdue":
            text = msg("REMINDER_OVERDUE", commitment=r["text"], date=next(c["due_date"] for c in commitments if c["commitment_id"] == r["commitment_id"]))
        else:
            text = msg("REMINDER_OWNER", commitment=r["text"], date=next(c["due_date"] for c in commitments if c["commitment_id"] == r["commitment_id"]))
        reminders.append({"kind": r["kind"], "recipient": r["recipient"], "scheduled_on": r["scheduled_on"], "text": text})
    # management by exception (2026-11-16): code marks what is late; the screen stays quiet when nothing is
    today = clock.today().isoformat()
    for c in commitments:
        c["overdue"] = bool(c["due_date"] and c["due_date"] < today and c["progress"] != "done")
    late = sum(c["overdue"] for c in commitments)
    status = {"overdue": late, "message": msg("TRACK_OVERDUE", count=f"{late} commitment{'s' if late > 1 else ''}") if late
              else msg("TRACK_ON_TRACK", date=cycle["next_review_date"] or "—")}
    return {"commitments": commitments, "reminders": reminders, "next_review_date": cycle["next_review_date"],
            "status": status, "focus_items": json.loads(cycle["focus_item_ids_json"] or "[]"),
            "owner_reminders_on": bool(cycle["owner_reminders_on"]), "monday_summary_on": bool(cycle["monday_summary_on"]),
            "summary_weekday": cycle["summary_weekday"] if "summary_weekday" in cycle.keys() else 0}


def review_evidence(con: sqlite3.Connection, team_id: str) -> dict:
    cycle = active_cycle(con, team_id)
    goal = current_goal(con, cycle["cycle_id"])
    kpi = None
    if goal:
        metric = goal["metric_id"]
        # the yearly values known today, so the screen can show the goal moves once a year and swings on its own (2026-11-23)
        history = [{"year": r["year"], "value": fmt_kpi(metric, Decimal(r["value"])), "raw": str(r["value"])}
                   for r in con.execute("SELECT v.year, v.value FROM kpi_values v JOIN business_years b USING (year) WHERE v.team_id=? "
                                        "AND v.metric_id=? AND b.available_on <= ? ORDER BY v.year",
                                        (team_id, metric, clock.today().isoformat()))]
        kpi = {"label": config.KPIS[metric][0], "better": config.KPIS[metric][1], "year": goal["baseline_year"],
               "before": fmt_kpi(metric, Decimal(goal["baseline_value"])),
               "next_value": msg("NEXT_VALUE", year=str((goal["baseline_year"] or 0) + 1)), "history": history}
    return {"kpi": kpi,
            "items": json.loads(cycle["focus_item_ids_json"]), "note": msg("EVIDENCE_NOTE")}


def carryovers(con: sqlite3.Connection, team_id: str) -> dict:
    """Step 1 "Still open from Cycle n" (SPEC 6.6): commitments carried into this cycle and the manager's choice."""
    cycle = active_cycle(con, team_id)
    rows = [dict(r) for r in con.execute(
        "SELECT k.carryover_id, k.choice, k.reason, c.commitment_id, c.item_id, c.text, c.progress, c.status, "
        "c.due_date, f.cycle_number AS from_cycle, f.cycle_id AS from_cycle_id FROM carryovers k JOIN commitments c USING (commitment_id) "
        "JOIN cycles f ON f.cycle_id = k.from_cycle_id WHERE k.to_cycle_id=? ORDER BY k.carryover_id", (cycle["cycle_id"],))]
    later = later_updates.latest(con)  # finished since (#107): nothing left to decide, unless it was already brought
    rows = [r for r in rows if r["choice"] == "bring" or later.get(r["commitment_id"], {}).get("status") != "done"]
    for r in rows:
        r["from_label"] = cycle_label(con, con.execute("SELECT * FROM cycles WHERE cycle_id=?", (r.pop("from_cycle_id"),)).fetchone())
    return {"carryovers": rows, "editable": 1 <= cycle["step"] <= 3 and cycle["reopened_from"] is None}


def review(con: sqlite3.Connection, team_id: str) -> dict:
    cycle = active_cycle(con, team_id)
    commitments = [dict(r) for r in con.execute("SELECT commitment_id,item_id,text,name,done_when,progress,status,due_date FROM commitments WHERE cycle_id=? AND retired=0 ORDER BY commitment_id", (cycle["cycle_id"],))]
    confirmed = con.execute("SELECT json FROM records WHERE cycle_id=? AND kind='review' AND replaced_by IS NULL ORDER BY record_id DESC LIMIT 1", (cycle["cycle_id"],)).fetchone()
    confirmed_body = json.loads(confirmed["json"]) if confirmed else None
    if confirmed_body and (cycle["step"] != 5 or confirmed_body.get("review_round", 1) != cycle["review_round"]):
        confirmed_body = None  # Keep going started a new round, or Edit reopened it: not confirmed now
    evidence = (confirmed_body or {}).get("evidence") or review_evidence(con, team_id)  # a record keeps its own values
    from core import team_check

    return {"draft": confirmed_body or _draft(con, cycle["cycle_id"], "review_draft", cycle["review_round"]), "confirmed": bool(confirmed_body),
            "team_check": team_check.manager_view(con, cycle),
            "commitments": commitments, "evidence": evidence,
            # one next step marked as suggested once the review is confirmed (2026-11-16)
            "suggested_next": __import__("core.state_machine", fromlist=["x"]).suggested_next([c["status"] for c in commitments])
            if confirmed_body else None}
