"""Code that runs agent modes: builds their inputs from the database, passes a ModeCall,
validates nothing itself (the runner guards), and writes drafts from what comes back.

Agents never see the database (AGENTS rule 3). MIN_N: no agent is called with results of a
team-survey below the threshold (SPEC 4.9).
"""

from __future__ import annotations

import sqlite3
import json
import re

import config
from agents import coach
from agents import results_analysis
from agents import plan_followup
from core import clock
from core.agent_runner import mode_caller
from core.records import new_draft
from core.messages import msg, unavailable
from core.team_members import all_names, replace_names
from core.results import team_results
from core.state_machine import current_ranking
from guard.output import GuardContext
from rag.retriever import search
from tools.model_tools import Session, ranking_view
from tools.ranking import RankingResult


def session(con: sqlite3.Connection, team_id: str, cycle_id: int) -> Session:
    rk = current_ranking(con, cycle_id)
    ranking = RankingResult.model_validate_json(rk["json"]) if rk else None
    results = team_results(con, team_id, rk["survey_id"]) if rk else None
    goal = con.execute("SELECT * FROM goals WHERE cycle_id=? AND replaced_on IS NULL", (cycle_id,)).fetchone()
    return Session(con=con, team_id=team_id, cycle_id=cycle_id, results=results, ranking=ranking, goal=goal,
                   goal_latest_available=_goal_latest(con, team_id, goal) is not None)


def _goal_latest(con, team_id, goal) -> sqlite3.Row | None:
    """GOAL.latest (SPEC 9.3): the latest business year available on today() after the goal's baseline."""
    if goal is None:
        return None
    return con.execute(
        "SELECT v.year, v.value FROM kpi_values v JOIN business_years b USING (year) "
        "WHERE v.team_id=? AND v.metric_id=? AND b.available_on <= ? AND v.year > ? ORDER BY v.year DESC LIMIT 1",
        (team_id, goal["metric_id"], clock.today().isoformat(), goal["baseline_year"])).fetchone()


def guard_context(s: Session, mode: str, inputs: list[str]) -> GuardContext:
    """Session team name, other team names, Q12 texts and the non-statistical inputs (SPEC 9.2)."""
    con = s.con
    own = con.execute("SELECT team_name FROM teams WHERE team_id=?", (s.team_id,)).fetchone()["team_name"]
    others = [r["team_name"] for r in con.execute("SELECT team_name FROM teams WHERE team_id != ?", (s.team_id,))]
    q12 = [r["text"] for r in con.execute("SELECT text FROM items")]
    ranks = [format(v.normalize(), "f") for row in (s.ranking.rows if s.ranking else [])
             for v in (row.r_mean, row.r_pct, row.combined)]
    return GuardContext(mode=mode, session_team_name=own, other_team_names=others, q12_texts=q12,
                        ranking=s.ranking, goal_latest_available=s.goal_latest_available,
                        non_stat_inputs=inputs + ranks + ["12"])


def write_cards(con: sqlite3.Connection, cycle_id: int, team_id: str) -> str | None:
    """Results Analysis card_rationales -> a `cards` draft (model or fallback). Returns the message to show when the
    model was not used (RATE_LIMITED or MODEL_UNAVAILABLE), else None; the draft keeps the reason (`model_error`)."""
    s = session(con, team_id, cycle_id)
    if s.ranking is None or s.results is None or s.results.hidden:
        return None
    from rag.retriever import search

    view = ranking_view(s)
    goal_label = config.KPIS[s.goal["metric_id"]][0] if s.goal else None
    picks = results_analysis.picks_from_view(view)
    item_text = {r["item_id"]: r["text"] for r in con.execute("SELECT item_id, text FROM items")}
    # SPEC 7.2: per pick search(item text, item_id, k=RAG_K_CARD); the SPEC 11 fallback is inside search()
    chunks = results_analysis.card_chunks(picks, search, item_text, k=config.RAG_K_CARD)
    # Decision History for the picks from agent.db (names replaced, no recorded means, no owners; SPEC 3.3)
    history = results_analysis.history_for_model(results_analysis.history_from_agent_db(config.AGENT_DB, team_id),
                                                 [p["item_id"] for p in picks])
    ctx = guard_context(s, "card_rationales", [goal_label or ""] + results_analysis.history_texts(history))
    ctx.allowed_chunks = {c["chunk_id"]: c["text"] for c in chunks}
    result = results_analysis.card_rationales(
        mode_caller(con, team_id), ranking_view=view, goal_label=goal_label, chunks=chunks, decision_history=history,
        ctx=ctx)
    cards = result.output or results_analysis.card_fallback(view)
    rk_id = con.execute("SELECT ranking_id FROM cycles WHERE cycle_id=?", (cycle_id,)).fetchone()[0]
    goal_id = s.goal["goal_id"] if s.goal else None
    payload = {**cards.model_dump(mode="json"), "model_error": result.error if result.source != "model" else None}
    new_draft(con, cycle_id, "cards", result.source, json.dumps(payload), {"ranking_id": rk_id, "goal_id": goal_id})
    return None if result.source == "model" else unavailable(result.error)


def write_kit(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict) -> str:
    """Create the kit (SPEC 5.2, 7.3): Coach generate_kit -> a `kit` draft (model or template fallback). Returns the
    draft source."""
    source, payload, meta = _build_kit(con, cycle, body)
    new_draft(con, cycle["cycle_id"], "kit", source, json.dumps(payload), meta)
    return source


KIT_PARTS = ("agenda", "questions_to_explore", "self_reflection", "follow_ups", "guidance", "goal_framing")


def regenerate_kit_part(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict) -> str | None:
    """Regenerate one part of the kit, or the chosen items in it, and keep everything else (user request 2026-11-02,
    OPEN_ITEMS #68). body: {"part": one of KIT_PARTS, "indexes": positions of the items to change, or none for the
    whole part}. The Coach writes a new kit for the same topics and length (one model call); code takes from it only
    what was chosen: a different question (same item first), guidance line or follow-up, or a new title and purpose
    for an agenda item, which keeps its minutes. Returns a message when nothing changed."""
    row = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='kit' ORDER BY version DESC LIMIT 1", (cycle["cycle_id"],)).fetchone()
    current = json.loads(row["json"])
    linked = json.loads(cycle["linked_items_json"] or "[]")
    ticked = current["ticked_items"]
    source, new, meta = _build_kit(con, cycle, {"opportunities": [i for i in ticked if i in linked[1:]], "minutes": current["minutes"],
                                                "include_strength": bool(linked) and linked[0] in ticked})
    if source != "model":
        return unavailable(new.get("model_error"))
    part, chosen = body["part"], body.get("indexes")
    merged = dict(current)
    if part == "follow_ups":
        rows = current["last_time"]
        fresh = [r["follow_up"] for r in new["last_time"]] if len(new["last_time"]) == len(rows) else []
        merged["last_time"] = [{**r, "follow_up": fresh[i]} if fresh and (chosen is None or i in chosen) else r for i, r in enumerate(rows)]
    elif part == "goal_framing":  # one line with its own citations, always as a whole
        merged["goal_framing"], merged["goal_framing_citation_ids"] = new["goal_framing"], new["goal_framing_citation_ids"]
    elif chosen is None:
        merged[part] = new[part]
    elif part == "agenda":
        old = current["agenda"]
        merged["agenda"] = [{**a, "title": new["agenda"][i]["title"], "purpose": new["agenda"][i]["purpose"], "kind": new["agenda"][i].get("kind", "discuss")}
                            if i in chosen and i < len(new["agenda"]) else a for i, a in enumerate(old)]
    else:
        items = list(current[part])
        taken = {q["text"] for q in items}
        pool = [q for q in new[part] if q["text"] not in taken]
        for i in sorted(chosen):
            pick = next((q for q in pool if q.get("item_id") == items[i].get("item_id")), None) or (pool[0] if pool else None)
            if pick is not None:
                items[i] = pick
                pool.remove(pick)
        merged[part] = items
    if merged == current:
        return msg("KIT_PART_UNCHANGED")
    # every passage a kept or new part cites keeps its source label
    seen = {c["chunk_id"] for c in current["sources"]}
    merged["sources"] = current["sources"] + [c for c in new["sources"] if c["chunk_id"] not in seen]
    merged["citation_ids"] = sorted(set(current.get("citation_ids", [])) | set(new.get("citation_ids", [])))
    new_draft(con, cycle["cycle_id"], "kit", "model", json.dumps(merged), meta)
    return None


ADJUST_NEW_QUESTIONS = 2  # new questions one chat request may add to the kit


def adjust_kit(con: sqlite3.Connection, cycle: sqlite3.Row, instruction: str) -> str | None:
    """SPEC 15.3 Coach `adjust_kit`, from a chat hand-off: a new kit draft for the same topics and length, shown on
    step 2 as "AI draft". Fallback: the current kit stays. Returns why nothing was written, or None."""
    from core.state_machine import stage

    row = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='kit' ORDER BY version DESC LIMIT 1",
                      (cycle["cycle_id"],)).fetchone()
    if row is None:
        return "There is no kit yet. Create it on Plan the meeting first."
    if stage(cycle) >= 3:
        return "The meeting is already recorded, so the kit is kept as it was."
    current = json.loads(row["json"])
    linked = json.loads(cycle["linked_items_json"] or "[]")
    ticked = current["ticked_items"]
    names = all_names(con, cycle["team_id"])
    # a length the manager names ("make it 20 minutes") is a kit setting, so code applies it (SPEC 2.4 lengths only)
    import re
    named = [int(n) for n in re.findall(r"\b(\d{2})\s*(?:-\s*)?min", instruction.lower()) if int(n) in config.KIT_MINUTES_OPTIONS]
    source, new, meta = _build_kit(con, cycle, {"opportunities": [i for i in ticked if i in linked[1:]],
                                                "minutes": named[-1] if named else current["minutes"],
                                                "include_strength": bool(linked) and linked[0] in ticked},
                                   adjust={"current": current, "instruction": replace_names(instruction, names)})
    if source != "model":
        return unavailable(new.get("model_error"))
    new["questions_from_team"] = current.get("questions_from_team", [])
    # the change the manager asked for, not a longer kit: the questions kept come first, then at most
    # ADJUST_NEW_QUESTIONS new ones
    kept = {q["text"] for q in current.get("questions_to_explore", [])}
    old = [q for q in new["questions_to_explore"] if q["text"] in kept]
    added = [q for q in new["questions_to_explore"] if q["text"] not in kept][:ADJUST_NEW_QUESTIONS]
    new["questions_to_explore"] = old + added
    new_draft(con, cycle["cycle_id"], "kit", "model", json.dumps(new), {**meta, "adjusted_in_chat": True})
    return None


def assistant(con: sqlite3.Connection, cycle: sqlite3.Row, request: str, question: str, history: list[dict]) -> dict:
    """SPEC 15.3 Plan & Follow-up assistant (chat hand-off). Needs at least one non-retired commitment. Returns
    {"text", "options"} or {"error": fixed message}."""
    rows = [{"text": r["text"], "item_id": r["item_id"], "status": r["progress"], "due_date": r["due_date"]}
            for r in con.execute("SELECT text, item_id, progress, due_date FROM commitments WHERE cycle_id=? AND retired=0 "
                                 "ORDER BY due_date, commitment_id", (cycle["cycle_id"],))]
    if not rows:
        return {"error": "There are no commitments yet. They are recorded on Record what was agreed."}
    names = all_names(con, cycle["team_id"])
    s = session(con, cycle["team_id"], cycle["cycle_id"])
    ctx = guard_context(s, "assistant", [question, cycle["next_review_date"] or ""] + [r["text"] for r in rows])
    result = plan_followup.assistant_reply(
        mode_caller(con, cycle["team_id"]), request=request, question=replace_names(question, names),
        history=[{**h, "text": replace_names(h["text"], names)} for h in history], commitments=rows,
        next_review_date=cycle["next_review_date"], ctx=ctx)
    if result.source != "model" or result.output is None:
        return {"error": msg("MODEL_UNAVAILABLE")}
    return {"text": result.output.text, "options": list(result.output.options_for_team)}


def explain_plan_check(con: sqlite3.Connection, cycle: sqlite3.Row):
    """SPEC 15.3 Plan `plan_check_text` (button on step 5): explain only the flags code found on the meeting draft,
    with d04 passages. Fallback: the template texts stay (nothing is written)."""
    from core.state_machine import ActionResult
    from rag.retriever import search

    draft = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='meeting_draft' ORDER BY version DESC LIMIT 1",
                        (cycle["cycle_id"],)).fetchone()
    # one entry per flag: the plan check lists a flag once per commitment it applies to
    flags = list({w["code"]: {"code": w["code"], "message": w["message"]}
                  for w in json.loads(draft["json"])["plan_check"]["warnings"]}.values())
    chunks = [{k: c.get(k) for k in ("chunk_id", "doc", "title", "page_or_section", "text")}
              for c in (search(query="signs of an effective team conversation commitments owners", doc="d04", k=2) or [])]
    s = session(con, cycle["team_id"], cycle["cycle_id"])
    ctx = guard_context(s, "plan_check_text", [f["message"] for f in flags])
    ctx.allowed_chunks = {c["chunk_id"]: c["text"] for c in chunks}
    result = plan_followup.plan_check_text(mode_caller(con, cycle["team_id"]), flags=flags, chunks=chunks, ctx=ctx)
    if result.source != "model" or result.output is None:
        return ActionResult(True, step=3, message=unavailable(result.error))
    new_draft(con, cycle["cycle_id"], "plan_check_text", "model",
              json.dumps({**result.output.model_dump(mode="json"), "flags": [f["code"] for f in flags],
                          "sources": [{k: c.get(k) for k in ("chunk_id", "doc", "title", "page_or_section")} for c in chunks]}), {})
    return ActionResult(True, step=3)


def _build_kit(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict, adjust: dict | None = None) -> tuple[str, dict, dict]:
    """The kit for the chosen topics and length: (source, draft payload, draft meta). Nothing is written.

    body: {"opportunities": [1 or 2 opportunity ids], "minutes": one of KIT_MINUTES_OPTIONS, "include_strength": bool}.
    The strength is in unless include_strength is false (OPEN_ITEMS #67). Code adds "Last time on {item}" (Decision History from agent.db, names already replaced) and the
    brought carry-overs; "Questions from the team" stay from the kit it replaces."""
    from rag.retriever import search

    s = session(con, cycle["team_id"], cycle["cycle_id"])
    linked = json.loads(cycle["linked_items_json"] or "[]")
    meta = {r["item_id"]: dict(r) for r in con.execute("SELECT item_id, text, manager_driven FROM items")}
    linked_items = [{"item_id": i, "role": "strength" if n == 0 else "opportunity",
                     "manager_driven": bool(meta.get(i, {}).get("manager_driven"))} for n, i in enumerate(linked)]
    ticked = (linked[:1] if body.get("include_strength", True) else []) + [o for o in (body.get("opportunities") or []) if o in linked[1:]]
    minutes = int(body["minutes"])
    goal_label = config.KPIS[s.goal["metric_id"]][0] if s.goal else None
    chunks = coach.kit_chunks(linked_items, ticked, search, {i: m["text"] for i, m in meta.items()},
                              k_item=config.RAG_K_KIT_ITEM, k_agenda=config.RAG_K_KIT_AGENDA)
    # "Last time on {item}": Decision History rows and earlier app commitments for the ticked items (agent.db: names
    # replaced, no owners, no recorded means). The Coach writes a follow-up question on each.
    history = results_analysis.history_from_agent_db(config.AGENT_DB, cycle["team_id"])
    carried_texts = {c["text"] for c in _brought_carryovers(con, cycle["cycle_id"])}
    last_time = [h for h in results_analysis.history_for_model(history, ticked)
                 if not (h.get("kind") == "commitment"
                         and (h.get("cycle_no", h.get("cycle")) == cycle["cycle_number"]  # this cycle is not "last time"
                              or h.get("action_text") in carried_texts))]  # brought carry-overs are listed separately
    mode = "adjust_kit" if adjust else "generate_kit"
    ctx = guard_context(s, mode, [goal_label or "", str(minutes)] + results_analysis.history_texts(last_time)
                        + ([adjust["instruction"]] if adjust else []))
    ctx.allowed_chunks = {c["chunk_id"]: c["text"] for c in chunks}
    inputs = dict(goal_label=goal_label, linked_items=linked_items, chunks=chunks, total_minutes=minutes, ctx=ctx,
                  ticked_items=ticked, last_time=last_time, item_texts={i: m["text"] for i, m in meta.items()})
    caller = mode_caller(con, cycle["team_id"])
    result = coach.adjust_kit(caller, current_kit=adjust["current"], instruction=adjust["instruction"], **inputs) \
        if adjust else coach.generate_kit(caller, **inputs)
    written = {f.ref: f.text for f in result.output.follow_ups}
    # every row gets a question: the Coach's (an AI draft) or the template
    last_time = [{**row, "follow_up": {"text": written[i], "source": "model"} if i in written
                  else {"text": msg("FOLLOW_UP_TEMPLATE"), "source": "template"}} for i, row in enumerate(last_time)]
    # Source labels for "Gallup" questions and guidance (SPEC 6.6): document and page of every passage given
    sources = [{k: c.get(k) for k in ("chunk_id", "doc", "title", "page_or_section")} for c in chunks]
    carryovers = [{k: c[k] for k in ("commitment_id", "text", "item_id", "due_date", "progress", "status")}
                  for c in _brought_carryovers(con, cycle["cycle_id"])]  # no owners on the kit
    earlier = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='kit' ORDER BY version DESC LIMIT 1", (cycle["cycle_id"],)).fetchone()
    payload = {**result.output.model_dump(mode="json"), "ticked_items": ticked, "minutes": minutes,
               "sources": sources, "last_time": last_time, "carryovers": carryovers,
               "questions_from_team": json.loads(earlier["json"]).get("questions_from_team", []) if earlier else [],
               "model_error": result.error}
    return result.source, payload, {"ticked_items": ticked, "minutes": minutes, "goal_id": s.goal["goal_id"] if s.goal else None}


def _cycle_items(con: sqlite3.Connection, cycle_id: int) -> list[dict]:
    row = con.execute("SELECT linked_items_json FROM cycles WHERE cycle_id=?", (cycle_id,)).fetchone()
    ids = json.loads(row["linked_items_json"]) if row else []
    return [dict(r) for r in con.execute("SELECT item_id, short_name FROM items WHERE item_id IN (%s)" % ",".join("?" * len(ids)), ids)] if ids else []


def _table_columns(con: sqlite3.Connection, table: str) -> set[str]:
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def _brought_carryovers(con: sqlite3.Connection, cycle_id: int) -> list[dict]:
    """Commitments the manager chose to bring into this cycle at step 1 (SPEC 5.2 Carry-over choice). Returns [] while
    the Part B `carryovers` table does not exist yet (task 03); see docs/OPEN_ITEMS.md."""
    if not {"commitment_id", "to_cycle_id", "choice"} <= _table_columns(con, "carryovers"):
        return []
    rows = con.execute(
        "SELECT c.commitment_id, c.text, c.item_id, c.due_date, c.owner_member_id, c.progress, c.status FROM carryovers k "
        "JOIN commitments c ON c.commitment_id = k.commitment_id WHERE k.to_cycle_id=? AND k.choice='bring' "
        "ORDER BY c.commitment_id", (cycle_id,))
    return [dict(r) for r in rows]


def _plan_rows(con: sqlite3.Connection, cycle_id: int) -> list[dict]:
    """The rows a meeting draft starts from: carry-overs brought at step 1 (`carried_over`), then this cycle's own
    commitments that are not retired (after Adjust the plan, SPEC 15.3). Both keep their id, so Confirm reconciles
    them: an unchanged row stays, a changed one becomes a new row with its progress and status."""
    brought = [{"commitment_id": c["commitment_id"], "text": c["text"], "item_id": c["item_id"], "due_date": c["due_date"],
                "owner_member_id": c["owner_member_id"], "carried_over": True, "is_suggestion": False}
               for c in _brought_carryovers(con, cycle_id)]
    own = [{**dict(r), "carried_over": False, "is_suggestion": False} for r in con.execute(
        "SELECT commitment_id, text, item_id, due_date, owner_member_id FROM commitments WHERE cycle_id=? AND retired=0 "
        "AND commitment_id NOT IN (SELECT commitment_id FROM carryovers WHERE to_cycle_id=?) ORDER BY commitment_id",
        (cycle_id, cycle_id))]
    return brought + own


def _prefilled_plan(con: sqlite3.Connection, cycle: sqlite3.Row, focus: list[str], due: str) -> tuple[list[str], list[dict]]:
    """Focus = the opportunities ticked for the meeting (step 2), unless focus items are already set; one row per focus
    item, its action = the first saved Gallup idea for it (or empty), due a week before the review. Code only, no model;
    it is a draft: Confirm writes the commitments."""
    if not focus:
        kit = con.execute("SELECT based_on_json FROM drafts WHERE cycle_id=? AND kind='kit' ORDER BY version DESC LIMIT 1",
                          (cycle["cycle_id"],)).fetchone()
        linked = json.loads(cycle["linked_items_json"] or "[]")
        ticked = json.loads(kit["based_on_json"] or "{}").get("ticked_items", []) if kit else []
        focus = [i for i in ticked if i in linked[1:]][:config.MAX_FOCUS_ITEMS]
    saved = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='action_ideas' ORDER BY draft_id DESC LIMIT 1",
                        (cycle["cycle_id"],)).fetchone()
    ideas = json.loads(saved["json"]).get("ideas", []) if saved else []
    first = {i: next((d["text"] for d in ideas if d["item_id"] == i), "") for i in focus}
    return focus, [{"commitment_id": None, "text": first[i], "item_id": i, "due_date": due, "owner_member_id": None,
                    "carried_over": False, "is_suggestion": False} for i in focus]


def _focus_so_far(cycle: sqlite3.Row, focus: list[str]) -> list[str]:
    """The draft's focus items, or the ones the cycle already confirmed (after Adjust the plan)."""
    return focus or json.loads(cycle["focus_item_ids_json"] or "[]")


EMPTY_EXTRACTION = {"key_points": [], "quotes": [], "focus_items": [], "first_review_date": None,
                    "first_review_date_is_suggestion": False, "commitments": [], "suggestions": [], "possible_names": [],
                    "citation_ids": []}


def organize_notes(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict):
    """Prepare private context, call the agent, then save a versioned meeting draft (SPEC 7.4, 5.2).

    Draft = the carried-over commitments brought at step 1 (marked `carried_over`, they keep their id, owner and due
    date), then the model's commitments. Fallback (model unavailable or contract failure) = the carried-over
    commitments only. First review date: the manager's, else a date from the notes (an "AI suggestion" when the notes
    did not state it), else meeting date + REVIEW_DEFAULT_DAYS. The plan check runs on the draft (SPEC 5.2)."""
    from datetime import date, timedelta

    from core.state_machine import ActionResult, _plan_payload
    names = all_names(con, cycle["team_id"])
    notes = replace_names(body.get("notes", ""), names)
    meeting_date = body.get("meeting_date") or clock.today().isoformat()
    kit = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='kit' ORDER BY version DESC LIMIT 1", (cycle["cycle_id"],)).fetchone()
    carryovers = _brought_carryovers(con, cycle["cycle_id"])
    from guard.input import leave_out_instructions
    from core.state_machine import log_event

    from core.identifying import generalize

    model_notes, left_out = leave_out_instructions(notes)  # #85: the notes are stored as typed; the model gets these
    model_notes = generalize(model_notes)  # judges: "the new hire", "she" also point to one person
    if left_out:  # SPEC 9.1 / 13.3 #24: the hit is logged (the count, not the text)
        log_event(con, cycle["team_id"], cycle["cycle_id"], "meeting", "notes_instructions_left_out",
                  {"hit": "injection", "sentences": left_out})  # the same "hit" as a blocked input
    ctx = guard_context(session(con, cycle["team_id"], cycle["cycle_id"]), "extract_notes", [model_notes, meeting_date])
    # the kit given to the model carries its passages' ids; citing one of them is not an unknown citation (SPEC 9.2)
    ctx.allowed_chunks = {c["chunk_id"]: "" for c in (json.loads(kit["json"]).get("sources") or [] if kit else [])}
    result = plan_followup.extract_notes(mode_caller(con, cycle["team_id"]), meeting_date=meeting_date, notes=model_notes,
                                         cycle_items=_cycle_items(con, cycle["cycle_id"]), kit=json.loads(kit["json"]) if kit else None,
                                         carryovers=carryovers, ctx=ctx)
    extraction = result.output.model_dump(mode="json") if result.output else dict(EMPTY_EXTRACTION)
    brought = _plan_rows(con, cycle["cycle_id"])
    # First review date (ENV-02): the manager's own pick wins; then a date the notes state; then the default. A date
    # only counts as the manager's when the manager chose it, so an earlier default never hides the date in the notes.
    if body.get("first_review_date") and body.get("first_review_date_manual"):
        review_date, review_suggestion, review_source = body["first_review_date"], False, "manager"
    elif extraction.get("first_review_date"):
        review_date, review_suggestion = extraction["first_review_date"], bool(extraction.get("first_review_date_is_suggestion"))
        review_source = "notes"
    else:
        review_date = (date.fromisoformat(meeting_date) + timedelta(days=config.REVIEW_DEFAULT_DAYS)).isoformat()
        review_suggestion, review_source = False, "default"
    commitments = brought + extraction["commitments"]
    payload = {"meeting_date": meeting_date, "notes": notes, "first_review_date": review_date,
               "first_review_date_is_suggestion": review_suggestion, "first_review_date_source": review_source,
               "focus_items": _focus_so_far(cycle, extraction["focus_items"]), "commitments": commitments, "extraction": extraction,
               "model_error": result.error}
    payload["plan_check"] = _plan_payload(con, cycle, {"commitments": commitments, "first_review_date": review_date})
    new_draft(con, cycle["cycle_id"], "meeting_draft", result.source, json.dumps(payload), {})
    con.execute("UPDATE cycles SET step=3 WHERE cycle_id=?", (cycle["cycle_id"],))
    # The draft is safely retained, but the manager must not mistake an empty fallback for an extraction.
    if result.error is not None:
        return ActionResult(True, step=3, message=unavailable(result.error))
    return ActionResult(True, step=3, message=msg("NOTES_LINES_LEFT_OUT") if left_out else None)


def _review_evidence_for_model(con: sqlite3.Connection, s, cycle: sqlite3.Row, held_date: str) -> tuple[dict | None, list[str]]:
    """SPEC 4.12 KPI evidence reduced to status and direction (tools.evidence.model_view); Q12 evidence item ids.
    Display values never reach the model (SPEC 4.13, 7.4)."""
    from datetime import date
    from decimal import Decimal

    from tools import evidence

    kpi = None
    if s.goal is not None:
        metric = s.goal["metric_id"]
        years = [(int(r["year"]), date.fromisoformat(r["available_on"]))
                 for r in con.execute("SELECT year, available_on FROM business_years")]
        values = {int(r["year"]): Decimal(str(r["value"])) for r in con.execute(
            "SELECT year, value FROM kpi_values WHERE team_id=? AND metric_id=? AND value IS NOT NULL",
            (s.team_id, metric))}
        kpi = evidence.kpi_evidence(metric, config.KPIS[metric][1], int(s.goal["baseline_year"]),
                                    date.fromisoformat(s.goal["set_on"]), date.fromisoformat(held_date), years, values,
                                    change_is_zero=lambda before, after: _kpi_change_is_zero(metric, before, after))
    q12: list = []  # TODO(task 03/05): q12_evidence needs the survey list with MIN_N; empty for the demo (no newer survey)
    view = evidence.model_view(kpi, q12)
    return view["kpi"], view["q12_items"]


def _kpi_change_is_zero(metric_id: str, before, after) -> bool:
    """SPEC 2.2: "same" when the DISPLAYED change is 0; the same rule as the Survey overview (views._kpi_change)."""
    from tools.stats import kpi_change
    return kpi_change(metric_id, after, before)["verdict"] == "same"


def action_ideas(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict):
    """Step 5, Find action ideas from Gallup (2026-11-16): ideas for the focus items, each from one passage, saved as
    an `action_ideas` draft; they are options in each commitment's Action field, never commitments by themselves. The
    same focus items reuse the saved ideas (AGENTS rule 7: no second model call)."""
    from core.state_machine import ActionResult
    from rag.retriever import search

    focus = list(dict.fromkeys(body.get("focus_items") or []))
    saved = con.execute("SELECT json FROM drafts WHERE cycle_id=? AND kind='action_ideas' AND source='model' "
                        "ORDER BY draft_id DESC LIMIT 1", (cycle["cycle_id"],)).fetchone()
    old = json.loads(saved["json"]) if saved else {}
    if saved and sorted(old.get("focus_items", [])) == sorted(focus) and all(i.get("why") for i in old.get("ideas", [])):
        return ActionResult(True, step=cycle["step"])  # ideas saved before they had a why (prompt v2) are asked again
    items = {r["item_id"]: dict(r) for r in con.execute("SELECT item_id, text, short_name FROM items")}
    chunks, seen = [], set()
    for item_id in focus:  # SPEC 7.2's retrieval for an item: its text, its filter, RAG_K_CARD passages
        for c in search(items[item_id]["text"], item_id=item_id, k=config.RAG_K_CARD):
            if c["chunk_id"] not in seen:
                seen.add(c["chunk_id"])
                chunks.append(c)
    s = session(con, cycle["team_id"], cycle["cycle_id"])
    ctx = guard_context(s, "action_ideas", [items[i]["short_name"] for i in focus])
    ctx.allowed_chunks = {c["chunk_id"]: c["text"] for c in chunks}
    result = plan_followup.action_ideas(mode_caller(con, cycle["team_id"]),
                                        focus_items=[{"item_id": i, "short_name": items[i]["short_name"]} for i in focus],
                                        chunks=chunks, ctx=ctx,
                                        goal_label=config.KPIS[s.goal["metric_id"]][0] if s.goal else None)
    by_id = {c["chunk_id"]: c for c in chunks}
    ideas = [{"item_id": i.item_id, "text": i.text, "why": i.why,
              "source": {"title": by_id[i.citation_ids[0]]["title"], "page": by_id[i.citation_ids[0]]["page_or_section"]}
              if i.citation_ids and i.citation_ids[0] in by_id else None}
             for i in (result.output.ideas if result.output else [])]
    new_draft(con, cycle["cycle_id"], "action_ideas", result.source,
              json.dumps({"focus_items": focus, "ideas": ideas, "model_error": result.error}), {})
    if result.error:
        return ActionResult(True, step=cycle["step"], message=unavailable(result.error))
    return ActionResult(True, step=cycle["step"], message=None if ideas else msg("IDEAS_NONE"))


def _plain_name(text: str) -> str:
    """Code's name for an action when the model gives none: its first 4 words, each capitalised."""
    words = re.sub(r"[^\w\s'-]", "", text).split()[:4]
    return " ".join(w[:1].upper() + w[1:] for w in words)


def action_names(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict):
    """Step 5, Suggest names (user request 2026-11-22): short names for the commitments, so the manager chooses one
    instead of writing it. One model call for all of them; without the model (or if its names fail the check) code
    names each from its own words. Saved as an `action_names` draft ({text: [names]}); nothing else changes."""
    from core.state_machine import ActionResult
    from core.team_members import all_names, replace_names

    texts = [str(c.get("text") or "").strip() for c in body.get("commitments") or []]
    texts = [t for t in dict.fromkeys(texts) if t]
    safe = [replace_names(t, all_names(con, cycle["team_id"])) for t in texts]  # AGENTS rule 20: no names to the model
    s = session(con, cycle["team_id"], cycle["cycle_id"])
    result = plan_followup.action_names(mode_caller(con, cycle["team_id"]), commitments=safe,
                                        ctx=guard_context(s, "action_names", safe))
    given = {n.index: n.options for n in result.output.names} if result.output else {}
    names = {t: given.get(i) or [_plain_name(safe[i])] for i, t in enumerate(texts)}
    new_draft(con, cycle["cycle_id"], "action_names", result.source, json.dumps({"names": names, "model_error": result.error}), {})
    return ActionResult(True, step=cycle["step"])


def fill_meeting_manually(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict):
    """Step 5 without AI (judges' feedback: HR may not allow notes to go to a model). The notes are kept, with names
    replaced, and the manager writes the commitments; nothing is sent anywhere."""
    from datetime import date, timedelta

    from core.state_machine import ActionResult

    meeting_date = body.get("meeting_date") or clock.today().isoformat()
    review = (date.fromisoformat(meeting_date) + timedelta(days=config.REVIEW_DEFAULT_DAYS)).isoformat()
    focus, rows = _focus_so_far(cycle, []), _plan_rows(con, cycle["cycle_id"])
    if not rows:  # nothing yet: start from a prefilled plan the manager only checks (user request 2026-11-16)
        focus, rows = _prefilled_plan(con, cycle, focus, (date.fromisoformat(review) - timedelta(days=7)).isoformat())
    payload = {"meeting_date": meeting_date, "notes": replace_names(body.get("notes") or "", all_names(con, cycle["team_id"])),
               "first_review_date": review, "first_review_date_is_suggestion": False, "first_review_date_source": "default",
               "focus_items": focus, "commitments": rows,
               "extraction": None, "model_error": None}
    payload["plan_check"] = _plan_payload_for(con, cycle, payload)
    new_draft(con, cycle["cycle_id"], "meeting_draft", "manager_edit", json.dumps(payload), {})
    con.execute("UPDATE cycles SET step=3 WHERE cycle_id=?", (cycle["cycle_id"],))
    return ActionResult(True, step=3)


def _plan_payload_for(con, cycle, payload):
    from core.state_machine import _plan_payload

    return _plan_payload(con, cycle, {"commitments": payload["commitments"], "first_review_date": payload["first_review_date"]})


def draft_review_summary(con: sqlite3.Connection, cycle: sqlite3.Row, body: dict):
    from core.state_machine import ActionResult
    s = session(con, cycle["team_id"], cycle["cycle_id"])
    texts = {str(r["commitment_id"]): r["text"] for r in con.execute(
        "SELECT commitment_id, text FROM commitments WHERE cycle_id=? AND retired=0", (cycle["cycle_id"],))}
    # The team-confirmed statuses being drafted at step 7 (not the stored progress / status columns).
    statuses = [{"text": texts[k], "status": v} for k, v in (body.get("statuses") or {}).items() if k in texts]
    from core import team_check
    body = team_check.with_answers(con, cycle, body)
    # a model gets no numbers (AGENTS rule 1): the score is shown next to the summary, not in it
    answers = {q: team_check.without_scores(body.get(f, "")) for q, f in team_check.FIELDS.items()}
    held_date = body.get("held_date") or clock.today().isoformat()
    kpi_view, q12_items = _review_evidence_for_model(con, s, cycle, held_date)
    goal_label = config.KPIS[s.goal["metric_id"]][0] if s.goal else None
    result = plan_followup.review_summary(mode_caller(con, cycle["team_id"]), statuses=statuses, answers=answers,
                                          kpi_evidence=kpi_view, q12_items=q12_items, goal_label=goal_label,
                                          # the commitment texts are inputs too, so quoting one is not an unverified quote
                                          ctx=guard_context(s, "review_summary",
                                                            list(answers.values()) + [x["text"] for x in statuses]))
    from api.views import review_evidence
    # Fallback: the manager writes the summary (SPEC 7.4), so a failed call keeps what was typed.
    summary = result.output.text if result.output else body.get("summary_text", "")
    payload = {**body, "summary_text": summary, "evidence": review_evidence(con, cycle["team_id"]),
               "model_error": result.error}
    new_draft(con, cycle["cycle_id"], "review_draft", result.source, json.dumps(payload), {}, cycle["review_round"])
    return ActionResult(True, step=5, message=result.error)
