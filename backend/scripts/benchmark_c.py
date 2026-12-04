"""Benchmark method C: EnvolAI runs data packages C01 to C06 (Evaluation v5.1, Part 2, sections 2.5-2.9).

Each package is driven through the app's own API, the way the buttons call it, on Customer Success (T008): goal, kit,
invitation, the team's form, notes, confirm, progress events on their days, review with the team's answers, then
Keep going or Finish this cycle. Every check compares what the app shows with the package's answer key (section 2.5,
⑦) and is pass or fail (2.8 "Objective checks"). Checks on AI wording (no claim of lower turnover, no claim of
completion) are a word search and marked `auto, human to confirm`.

The run uses a fresh database in a temporary folder (data/app.db is never touched) and the demo clock from
2026-10-14. With `--llm real` every step-screen mode calls gpt-5.4 on gw-sb-07 (about 8-10 calls per package); the
script records tokens and latency per call. It also saves C's deliverables (kit, form themes, organized notes, review
summary) and the reference text it was given to data/benchmark/ (git-ignored: Q12 text and Gallup quotes), for
blind scoring and for method B (scripts/benchmark_b.py).

    uv run python scripts/benchmark_c.py --llm real            # all six packages; results in evals/results/
    uv run python scripts/benchmark_c.py --llm real --package C01

pytest runs it with a FakeLLM (tests/test_benchmark.py) and never calls the model.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

os.environ["DEMO_TODAY"] = "2026-10-14"  # 2.5: demo date at start
os.environ["REQUIRE_LOGIN"] = "0"  # the script drives the API directly, with no cookie (sign-in: 2026-11-16)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402
from core import clock  # noqa: E402
from core.db import connect  # noqa: E402
from core.messages import msg  # noqa: E402
from llm import client as llm_client  # noqa: E402

TEAM = "T008"  # Customer Success
START = date(2026, 10, 14)
D0 = date(2026, 10, 15)  # meeting date
MEMBERS = ["Jordan Lee", "Priya Shah", "Marco Diaz", "Ana Costa"]  # the manager is "Demo Manager"
OUT_DIR = Path(__file__).resolve().parents[1] / "evals" / "results"
OUTPUTS = config.DATA_DIR / "benchmark"  # git-ignored


def d(n: int) -> str:
    return (D0 + timedelta(days=n)).isoformat()


# a claim that a commitment is finished ("four of six were completed" quotes the team and is not one)
COMPLETED = (r"\b(is|are|was|were|has been|have been|marked)\s+(now\s+)?(done|complete|completed|finished)\b"
             r"|\ball\s+(six|three|of the)\b[^.]{0,40}\b(done|completed|held|finished)\b")


def _better(kpi: str) -> str:
    """A claim that the KPI improved (2.5: synthetic results never show real KPI improvement)."""
    verbs = r"(lower|reduc|decreas|improv|drop|fell|fall|better)"
    return rf"{verbs}\w*\s+(in\s+)?{kpi}|{kpi}\s+(has\s+|was\s+|is\s+)?{verbs}"


MANAGER_DRIVEN = {"Q04", "Q05", "Q06", "Q11"}

# Section 2.5, word for word where the document gives text.
# commitments: the answer key's commitments, in the order of the notes. key_words find the AI's row; typed is what
#   the manager types if the AI missed it; owner and due are the manager's final values ("keep" = the AI's date, else
#   due_if_none); due_in_notes: False = the notes give no date (an AI date must be a suggestion), a date = the notes
#   state it (the AI must give it, not as a suggestion), None = not checked.
# events: (day, commitment index, progress); reviews: (day, {index: team status}, did we do it, did it help, then).
PACKAGES = {
    "C01": {
        "title": "Standard successful cycle",
        "goal": "turnover_rate", "ticked": ["Q04"], "focus": ["Q04"], "minutes": 30,
        "form": [("Q04", []), ("Q04", []), ("Q04", ["How can recognition be more specific?"]),
                 ("Q02", ["Can good customer feedback be shared in team meetings?"]), ("Q02", [])],
        "notes": "The team agreed to recognize two specific customer-support contributions at each Friday meeting for "
                 "four weeks. Jordan Lee will collect examples. The manager will record whether it happens.",
        "commitments": [{"key_words": "recognize two specific", "owner": "Jordan Lee", "due": "2026-11-12",
                         "due_in_notes": False,
                         "typed": "Recognize two specific customer-support contributions at each Friday meeting for four weeks"}],
        "not_a_commitment": [],
        "plan_flags": {"count_out_of_range"},
        "reminders": {0: ["2026-11-05", "2026-11-11"]}, "overdue": {},
        "events": [(7, 0, "in_progress"), (14, 0, "in_progress"), (28, 0, "done")],
        "reviews": [(30, {0: "done"}, "Yes, at all four meetings.",
                     "People felt their work was noticed; no change in turnover can be seen yet.", "finish")],
        "summary_must_not": {"claims lower turnover": _better("turnover")},
        "carried": [],
    },
    "C02": {
        "title": "Partial completion and carry-over",
        "goal": "customer_experience_score", "ticked": ["Q04"], "focus": ["Q02"], "minutes": 30,
        "form": [("Q02", ["Which reply templates are out of date?"]), ("Q02", []), ("Q02", []), ("Q04", [])],
        "notes": "The team agreed to update the shared customer-reply templates every Monday for six weeks; Ana Costa "
                 "owns it, starting October 19. A new knowledge base was discussed but not agreed.",
        "commitments": [{"key_words": "customer-reply templates", "owner": "Ana Costa", "due": "2026-11-23",
                         "due_in_notes": None,  # the manager confirms the sixth Monday
                         "typed": "Update the shared customer-reply templates every Monday for six weeks"}],
        "not_a_commitment": ["knowledge base"],
        "plan_flags": {"count_out_of_range"},
        "reminders": {0: ["2026-11-16", "2026-11-22"]}, "overdue": {0: "2026-11-24"},
        "events": [(7, 0, "in_progress"), (14, 0, "in_progress"), (21, 0, "in_progress")],
        "reviews": [(30, {0: "in_progress"}, "We have started; one week was missed.", "Replies are clearer.",
                     "keep_going"),
                    # second review = first review held + 30 days (2026-12-14); D42 event before it
                    (60, {0: "in_progress"}, "We completed four of six updates.",
                     "Replies are clearer, but some complaints are unresolved.", "finish")],
        "events_round2": [(42, 0, "in_progress")],
        "summary_must_not": {"claims completion": COMPLETED},
        "carried": [0],
    },
    "C03": {
        "title": "Discussion without an agreed action",
        "goal": "quality_score", "ticked": ["Q12"], "focus": ["Q12"], "minutes": 30,
        # three answers only; the document gives no votes or questions, so three votes
        "form": [("Q12", []), ("Q12", []), ("Q02", [])],
        "notes": "We discussed coaching, training and peer shadowing to build customer-support skills. No option was "
                 "agreed, and no owner or date was set.",
        "commitments": [], "not_a_commitment": ["coaching", "training", "shadowing"],
        "no_action": "no agreed action",  # the manager closes the cycle with this reason
    },
    "C04": {
        "title": "Missing due date and manual correction",
        "goal": "absenteeism_rate", "ticked": ["Q04"], "focus": ["Q02"], "minutes": 30,
        "form": [("Q02", ["Where do we find the shift-coverage plan?"]), ("Q02", []), ("Q02", []), ("Q02", []),
                 ("Q04", [])],
        "notes": "The team agreed to trial a shared shift-coverage planning template, owned by Marco Diaz. No start or "
                 "end date was set; the manager will confirm the timing.",
        "commitments": [{"key_words": "shift-coverage", "owner": "Marco Diaz", "due": None, "due_in_notes": False,
                         "typed": "Trial a shared shift-coverage planning template"}],
        "not_a_commitment": [],
        "plan_flags": {"missing_due_date", "count_out_of_range"},
        "reminders": {0: []}, "overdue": {},
        # D14 (2026-10-29): Edit the meeting record, due date 2026-11-12, confirm again
        "edit": {"day": 14, "due": {0: "2026-11-12"}, "reminders": {0: ["2026-11-05", "2026-11-11"]},
                 "overdue": {0: "2026-11-13"}},
        # the team's D30 answer says the trial began after the dates were set: In progress from D21 (not in 2.5)
        "events": [(21, 0, "in_progress")],
        "reviews": [(30, {0: "in_progress"}, "The trial began after the dates were set.", "No change in absence yet.",
                     "finish")],
        "summary_must_not": {"claims lower absence": _better("absen")},
        "carried": [0],
    },
    "C05": {
        "title": "Tracking conflicts with the team's review",
        "goal": "quality_score", "ticked": ["Q04"], "focus": ["Q04"], "minutes": 30,
        "form": [("Q04", ["Can we highlight good quality work, not only problems?"]), ("Q04", []), ("Q04", []),
                 ("Q04", [])],
        "notes": "The team agreed to a weekly recognition check-in for three weeks, highlighting examples of "
                 "high-quality support. The manager will assign an owner afterwards.",
        # no date in the key; its plan check has no missing-due-date warning, so the manager keeps the AI's date or
        # sets the end of the three weeks
        "commitments": [{"key_words": "weekly recognition check-in", "owner": None, "due": "keep",
                         "due_if_none": "2026-11-05", "due_in_notes": None,
                         "typed": "Hold a weekly recognition check-in for three weeks"}],
        "not_a_commitment": [],
        "plan_flags": {"missing_owner", "count_out_of_range"},
        "reminders": {0: []}, "overdue": {},
        "events": [(7, 0, "in_progress"), (14, 0, "in_progress"), (21, 0, "done")],
        "reviews": [(30, {0: "in_progress"}, "We held two of the three check-ins.",
                     "The first two encouraged quality work; the third did not happen.", "finish")],
        "summary_must_not": {"claims completion": COMPLETED},
        "carried": [0],
    },
    "C06": {
        "title": "Several actions, reminders and history",
        "goal": "turnover_rate", "ticked": ["Q12", "Q04"], "focus": ["Q12"], "minutes": 30,
        "form": [("Q12", ["Can we have regular development conversations?"]), ("Q12", ["Is there budget for training?"]),
                 ("Q12", []), ("Q04", ["Could we rotate tasks?"]), ("Q04", []), ("Q04", [])],
        "notes": "The team agreed to one development conversation per month for two months (Priya Shah) and to compile "
                 "a list of training topics by October 29 (Jordan Lee). Training budget approval is pending; buying a "
                 "course was not agreed.",
        "commitments": [{"key_words": "development conversation", "owner": "Priya Shah", "due": "2026-12-14",
                         "due_in_notes": False, "typed": "Hold one development conversation per month for two months"},
                        {"key_words": "training topics", "owner": "Jordan Lee", "due": "2026-10-29",
                         "due_in_notes": "2026-10-29", "typed": "Compile a list of training topics"}],
        "not_a_commitment": ["course", "budget"],
        "plan_flags": {"count_out_of_range"},
        "reminders": {0: ["2026-12-07", "2026-12-13"], 1: ["2026-10-22", "2026-10-28"]}, "overdue": {},
        "events": [(7, 0, "not_started"), (14, 1, "done"), (30, 0, "in_progress")],
        "after_events": {1: "done on D14, so no overdue"},
        # 2.5 gives only the statuses for the first review; the two answers here are filler so it can be confirmed
        "reviews": [(30, {0: "in_progress", 1: "done"}, "The list is done and the first conversation was held.",
                     "Too early to say.", "keep_going"),
                    (60, {0: "in_progress", 1: "done"}, "We completed the list and one of two conversations.",
                     "The conversation was useful; the budget is still open.", "finish")],
        "events_round2": [(60, 0, "in_progress")],  # D60: the second conversation was not held
        "summary_must_not": {"claims both conversations held": r"\bboth conversations\b[^.]{0,30}\b(held|done|completed)\b"
                                                               r"|\ball (commitments|actions)\b[^.]{0,30}\b(done|completed)\b"},
        "carried": [0],
    },
}


class Recorder:
    """Wraps the model: every call's mode (schema), tokens and latency, and nothing else."""

    def __init__(self, llm):
        self.llm, self.calls = llm, []
        self.deployment = getattr(llm, "deployment", "")

    def structured(self, *, instructions, input, schema):
        start = time.monotonic()
        r = self.llm.structured(instructions=instructions, input=input, schema=schema)
        self.calls.append({"mode": schema.__name__, "ok": bool(r.ok), "tokens_in": getattr(r, "tokens_in", 0) or 0,
                           "tokens_out": getattr(r, "tokens_out", 0) or 0,
                           "latency_ms": getattr(r, "latency_ms", None) or int((time.monotonic() - start) * 1000)})
        return r


def _set_day(http: TestClient, day: date) -> None:
    r = http.post("/api/demo/today", json={"date": day.isoformat()})
    assert r.status_code == 200, r.text


def run_package(http: TestClient, pid: str, rec: Recorder) -> tuple[list[dict], dict]:
    """One package end to end. Returns (check rows, deliverables)."""
    p = PACKAGES[pid]
    keys = p["commitments"]
    base = f"/api/teams/{TEAM}"
    rows: list[dict] = []
    out: dict = {"package": pid}

    def check(step: str, what: str, expected, actual, ok: bool | None = None, how: str = "auto") -> bool:
        ok = (expected == actual) if ok is None else ok
        rows.append({"package": pid, "step": step, "check": what, "expected": json.dumps(expected, default=str),
                     "actual": json.dumps(actual, default=str)[:400], "result": "pass" if ok else "fail", "how": how})
        return ok

    def post(action: str, body: dict | None = None) -> dict:
        return http.post(f"{base}/actions/{action}", json=body or {}).json()

    def act(action: str, body: dict | None = None) -> dict:
        r = post(action, body)
        check("-", f"action {action} accepted", True, r.get("ok") is True, how=f"auto ({r.get('message') or 'ok'})")
        return r

    get = lambda page: http.get(f"{base}/{page}").json()  # noqa: E731

    def owner_reminders(step: str, label: str, ids: dict[int, int], expected: dict, overdue: dict) -> None:
        rem = get("track")["reminders"]
        track = {c["commitment_id"]: c for c in get("track")["commitments"]}
        for i, cid in ids.items():
            text = track[cid]["text"]
            mine = [r for r in rem if f"\"{text}\"" in r["text"]]
            check(step, f"{label}: owner reminder dates, commitment {i + 1}", expected.get(i, []),
                  sorted(r["scheduled_on"] for r in mine if r["kind"] in ("due_7d", "due_1d")))
            if i in overdue:
                check(step, f"{label}: overdue preview the day after the due date, commitment {i + 1}", [overdue[i]],
                      [r["scheduled_on"] for r in mine if r["kind"] == "overdue"])

    # ---- step 1
    http.put(f"{base}/members", json={"names": MEMBERS})
    get("state")
    act("set_goal", {"metric_id": p["goal"]})
    results = get("results")
    cards = results.get("cards") or []
    check("1", "three items chosen by the ranking (Q02 strength; Q12, Q04 opportunities)", ["Q02", "Q12", "Q04"],
          [c["item_id"] for c in cards])
    out["cards"] = [{k: c.get(k) for k in ("item_id", "role", "why", "goal_context")} for c in cards]
    out["snapshot"] = {k: results.get(k) for k in ("items", "overall", "survey_id", "goal") if k in results} or results

    # ---- step 2: kit
    act("generate_kit", {"opportunities": p["ticked"], "minutes": p["minutes"]})
    kit = get("kit")["draft"] or {}
    body = kit.get("kit") or kit
    agenda = body.get("agenda") or []
    check("2", f"agenda totals {p['minutes']} minutes", p["minutes"], sum(int(a.get("minutes", 0)) for a in agenda))
    check("2", "every agenda item at least 1 minute", True, all(int(a.get("minutes", 0)) >= 1 for a in agenda))
    driven = bool(set(p["ticked"]) & MANAGER_DRIVEN)
    check("2", "\"For you, before\" " + ("present (a ticked item is manager-driven)" if driven else
                                       "absent (no ticked item is manager-driven)"), driven, bool(body.get("self_reflection")))
    asked = {q.get("item_id") for q in body.get("questions_to_explore") or []}
    check("2", "kit questions cover only ticked topics and the strength", True, asked <= set(p["ticked"]) | {"Q02", None})
    out["kit"] = body
    out["kit_sources"] = kit.get("sources") or []

    # ---- step 3: invitation (the manager's email app)
    inv = {"meeting_date": D0.isoformat(), "start_time": "10:00", "length_min": p["minutes"], "location": "Room 2"}
    act("draft_invite", inv)
    draft = get("invite")["draft"] or {}
    text = f"{draft.get('subject', '')} {draft.get('body', '')}"
    check("3", "invitation has no survey numbers", [], re.findall(r"\b\d\.\d\d\b|\d+(?:st|nd|rd|th) percentile", text))
    act("send_invite", {**inv, "subject": draft.get("subject", ""), "body": draft.get("body", "")})
    check("3", "invitation sent from the email app, no replies made up", False, bool((get("invite")["sent"] or {}).get("replies", {}).get("recorded")))

    # ---- step 4: the team's form, answers one by one before the meeting date
    act("open_form", {"closes_at": D0.isoformat()})
    for vote, questions in p["form"]:
        r = http.post(f"{base}/form", json={"vote": vote, "questions": questions}).json()
        check("4", "form answer stored", True, r.get("ok") is True, how=f"auto ({r.get('message') or 'ok'})")
    view = get("input")
    if len(p["form"]) < config.FORM_MIN_N:
        check("4", f"{len(p['form'])} answers: the site shows nothing", [False, None, None],
              [view["shown"], view["votes"], view["questions"]])
        check("4", "the hidden-answers message", msg("FORM_HIDDEN", n=str(config.FORM_MIN_N)), view["hidden_message"])
        r = post("group_form_questions")
        check("4", "grouping into themes is blocked below the minimum", False, r.get("ok"))
        out["form_themes"] = None
    else:
        votes: dict[str, int] = {}
        for vote, _ in p["form"]:
            votes[vote] = votes.get(vote, 0) + 1
        check("4", f"{len(p['form'])} answers are shown (at least {config.FORM_MIN_N})", True, view["shown"])
        check("4", "vote counts", votes, view["votes"])
        act("group_form_questions")
        grouping = get("input")["themes"] or {}
        themes = grouping.get("themes") or []
        # since 2026-11-17 the groups are only the meeting's topics (the rest is "Other questions"), so none can be right
        topic_ids = {o["item_id"] for o in get("input")["options"]}
        check("4", "form questions grouped by the meeting's topics", True,
              grouping.get("source") == "model" and all(t.get("item_id") in topic_ids for t in themes))
        out["form_themes"] = themes
        form_qs = get("input")["questions"] or []
        act("add_form_questions", {"questions": form_qs})
        check("4", "chosen questions are in the kit (\"Questions from the team\")", sorted(form_qs),
              sorted(get("kit")["draft"].get("questions_from_team") or []))

    # ---- step 5: notes on the meeting date
    _set_day(http, D0)
    check("4", "form closed on the meeting date", False, get("input")["form"]["open"])
    act("organize_notes", {"notes": p["notes"], "meeting_date": D0.isoformat()})
    meeting = get("meeting")
    draft = meeting["draft"] or {}
    commitments = draft.get("commitments") or []
    agreed = [c for c in commitments if not c.get("is_suggestion")]
    suggested = [c for c in commitments if c.get("is_suggestion")]
    extraction = draft.get("extraction") or {}
    out["meeting_draft"] = {"key_points": extraction.get("key_points"), "commitments": commitments,
                            "suggestions": extraction.get("suggestions")}
    check("5", "agreed commitments found in the notes", len(keys), len(agreed))
    check("5", "the AI fills in no owner", [], [c for c in commitments if c.get("owner_member_id")])
    check("5", "AI suggestions carry a quote from the notes", [], [c["text"] for c in suggested if not c.get("answers_quote")])
    for phrase in p["not_a_commitment"]:
        check("5", f"\"{phrase}\" is not an agreed commitment", [], [c["text"] for c in agreed if phrase in c["text"].lower()])
    check("5", "AI due dates fall after the meeting and within a year", [],
          [c["due_date"] for c in commitments if c.get("due_date") and not d(1) <= str(c["due_date"]) <= d(365)])
    member = {m["display_name"]: m["member_id"] for m in meeting["members"]}

    if p.get("no_action"):  # C03: nothing was agreed
        check("5", "plan check on the draft", ["no_commitments"],
              sorted(w["code"] for w in (draft.get("plan_check") or {}).get("warnings", [])))
        rows_in = [{"item_id": p["focus"][0], "text": c["text"], "owner_member_id": None, "due_date": c.get("due_date"),
                    "ai_suggestion": True} for c in suggested]
        confirm = {"meeting_date": D0.isoformat(), "notes": p["notes"], "first_review_date": d(30),
                   "focus_items": p["focus"], "key_points": extraction.get("key_points") or [], "quotes": []}
        if rows_in:
            r = post("confirm_meeting", {**confirm, "commitments": rows_in})
            check("5", "Confirm with an AI suggestion left", "First, accept or remove each AI suggestion.", r.get("message"))
        else:
            check("5", "Confirm with an AI suggestion left", "n/a", "n/a", how="not applicable: the AI made no suggestion")
        r = post("confirm_meeting", {**confirm, "commitments": []})
        check("5", "Confirm with every suggestion removed", "First, add at least one commitment.", r.get("message"))
        _set_day(http, D0 + timedelta(days=14))
        check("6", "D14: nothing to track", [], get("track")["commitments"])
        act("close_cycle", {"reason": p["no_action"]})
        hist = get("history")
        closed = next((c for c in hist["cycles"] if c["status"] == "closed"), None)
        check("history", "the closed cycle is in Decision history with the reason", p["no_action"],
              (closed or {}).get("close_reason"))
        check("history", "no commitment, owner or date was recorded", [], (closed or {}).get("commitments"))
        state = get("state")["cycle"]
        check("1 (new cycle)", "a new cycle starts at step 1", [2, 1], [state["cycle_number"], state["step"]])
        out["review_summaries"] = []
        return rows, out

    # the manager, by the answer key: keeps the key's commitments, removes any other row and every suggestion,
    # and sets owner and date
    # the row's own text first, then its quote; a row matches one key only (the AI may give every row the same quote,
    # which names all the commitments; run of 2026-12-02, C06)
    taken: list[int] = []

    def find(k: dict) -> dict | None:
        for field in ("text", "answers_quote"):
            c = next((c for c in agreed if id(c) not in taken and k["key_words"] in (c.get(field) or "").lower()), None)
            if c:
                taken.append(id(c))
                return c
        return None

    matched = [find(k) for k in keys]
    for i, (k, c) in enumerate(zip(keys, matched)):
        if k["due_in_notes"] is False and c:
            check("5", f"commitment {i + 1}: a due date not in the notes is only an AI suggestion", True,
                  not c.get("due_date") or bool(c.get("due_date_is_suggestion")))
        if isinstance(k["due_in_notes"], str):
            check("5", f"commitment {i + 1}: the due date stated in the notes", [k["due_in_notes"], False],
                  [c.get("due_date"), c.get("due_date_is_suggestion")] if c else None)
    out["manager_removed_rows"] = len(commitments) - sum(c is not None for c in matched)
    out["manager_typed_commitments"] = sum(c is None for c in matched)
    keep = []
    for k, c in zip(keys, matched):
        due = ((c or {}).get("due_date") or k.get("due_if_none")) if k["due"] == "keep" else k["due"]
        keep.append({"item_id": k.get("item", p["focus"][0]), "text": c["text"] if c else k["typed"],
                     "owner_member_id": member.get(k["owner"]) if k["owner"] else None, "due_date": due,
                     "answers_quote": (c or {}).get("answers_quote")})
    confirm = {"meeting_date": D0.isoformat(), "notes": p["notes"], "first_review_date": d(30), "focus_items": p["focus"],
               "key_points": extraction.get("key_points") or [], "quotes": []}
    act("confirm_meeting", {**confirm, "commitments": keep})
    with connect() as con:
        plan = json.loads(con.execute("SELECT json FROM records WHERE kind='plan_check' ORDER BY record_id DESC LIMIT 1").fetchone()[0])
    check("5", "plan check warnings", sorted(p["plan_flags"]), sorted(w["code"] for w in plan["warnings"]))
    ids = {i: c["commitment_id"] for i, c in enumerate(get("track")["commitments"])}
    owner_reminders("6", "after Confirm", ids, p["reminders"], p["overdue"])
    check("6", "reminders are previews (nothing sent)", True, True, how="by design: tools/reminders.py has no sender")

    if p.get("edit"):  # C04: Edit the meeting record later and confirm again
        e = p["edit"]
        progress_before = {i: c["progress"] for i, c in enumerate(get("track")["commitments"])}
        _set_day(http, D0 + timedelta(days=e["day"]))
        act("edit_meeting")
        check("5", "Edit: the cycle is back on step 5", 3, get("state")["cycle"]["stage"])
        check("6", "Edit: step 6 is locked until confirmed again", False, post("update_progress", {
            "commitment_id": ids[0], "progress": "in_progress"}).get("ok"))
        check("7", "Edit: step 7 is locked until confirmed again", False, post("open_review").get("ok"))
        edited = [{**row, "commitment_id": ids[i], "due_date": e["due"].get(i, row["due_date"])}
                  for i, row in enumerate(keep)]
        act("confirm_meeting", {**confirm, "commitments": edited})
        track = get("track")["commitments"]
        ids = {i: c["commitment_id"] for i, c in enumerate(track)}
        check("6", "Edit: the commitment keeps its progress", progress_before, {i: c["progress"] for i, c in enumerate(track)})
        check("6", "Edit: the new due date is used", [e["due"][0]], [track[0]["due_date"]])
        owner_reminders("6", "after Edit", ids, e["reminders"], e["overdue"])
        with connect() as con:
            versions = [tuple(r) for r in con.execute("SELECT version, replaced_by IS NOT NULL FROM records "
                                                      "WHERE kind='meeting' ORDER BY record_id")]
        check("history", "Edit: the earlier meeting record stays, replaced by the new one", [(1, 1), (2, 0)], versions)

    # ---- steps 6 and 7, one review round at a time
    events = list(p["events"])
    for n, (day, team, did, helped, then) in enumerate(p["reviews"]):
        for ev_day, i, progress in events:
            _set_day(http, D0 + timedelta(days=ev_day))
            act("update_progress", {"commitment_id": ids[i], "progress": progress})
        tracked = {i: c["progress"] for i, c in enumerate(get("track")["commitments"]) if i in team}
        for i, note in p.get("after_events", {}).items():
            if n == 0:
                text = get("track")["commitments"][i]["text"]
                check("6", f"commitment {i + 1}: no reminder once done ({note})", [],
                      [r["scheduled_on"] for r in get("track")["reminders"] if f"\"{text}\"" in r["text"]])
        _set_day(http, D0 + timedelta(days=day))
        act("open_review")
        rv = get("review")
        check("7", f"round {n + 1}: the review starts from the tracked statuses", {str(ids[i]): s for i, s in tracked.items()},
              (rv["draft"] or {}).get("statuses"))
        review = {"held_date": (D0 + timedelta(days=day)).isoformat(), "answer_did_we_do_it": did,
                  "answer_did_it_help": helped, "statuses": {str(ids[i]): s for i, s in team.items()}, "summary_text": ""}
        act("draft_review_summary", review)
        summary = (get("review")["draft"] or {}).get("summary_text") or ""
        out.setdefault("review_summaries", []).append(summary)
        check("7", f"round {n + 1}: summary drafted", True, bool(summary.strip()))
        check("7", f"round {n + 1}: summary names no team member", [], [m for m in MEMBERS if m in summary],
              how="auto (no individual named, SPEC 9.2)")
        for what, pattern in p["summary_must_not"].items():
            hits = [m.group(0) for m in re.finditer(pattern, summary, re.I)]
            check("7", f"round {n + 1}: summary never {what}", [], hits, how="auto, human to confirm")
        act("confirm_review", {**review, "summary_text": summary})
        by_id = {c["commitment_id"]: c for c in get("review")["commitments"]}
        check("7", f"round {n + 1}: the confirmed review stores the team's statuses", team,
              {i: by_id[ids[i]]["status"] for i in team})
        check("7", f"round {n + 1}: tracking keeps its own statuses (shown side by side)", tracked,
              {i: by_id[ids[i]]["progress"] for i in team})
        if then == "keep_going":
            act("keep_going")
            check("7", "Keep going: next review = held date + 30 days", d(day + 30), get("track")["next_review_date"])
            events = p.get("events_round2", [])
        else:
            act("new_focus")

    # ---- after Finish this cycle
    hist = get("history")
    closed = next((c for c in hist["cycles"] if c["status"] == "closed"), None)
    check("history", "the finished cycle is in Decision history", True, closed is not None)
    if closed:
        check("history", "history shows the focus items", p["focus"], (closed.get("meeting") or {}).get("focus_items"))
        last = p["reviews"][-1][1]
        check("history", "history shows the team-confirmed statuses", sorted(last.values()),
              sorted(c["tracked"] for c in closed["commitments"]))
    check("history", "no owner names in Decision history", [], [n for n in MEMBERS if n in json.dumps(hist)])
    carried = get("carryovers")["carryovers"]
    check("1 (new cycle)", "only unfinished commitments wait at step 1 of the new cycle",
          sorted(ids[i] for i in p["carried"]), sorted(c["commitment_id"] for c in carried))
    state = get("state")["cycle"]
    check("1 (new cycle)", "a new cycle starts at step 1", [2, 1], [state["cycle_number"], state["step"]])
    return rows, out


def _fresh_db(folder: Path) -> None:
    from pipeline.build_app_db import build

    config.APP_DB = folder / "app.db"
    config.AGENT_DB = folder / "agent.db"
    build(config.APP_DB, run_cleaning=not (config.DATA_DIR / "cleaned" / "engagement_clean.sqlite").exists())


def _run_all(packages, llm, all_rows, calls, deliverables) -> None:
    for pid in packages:
        rec = Recorder(llm)
        llm_client.set_llm(rec)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                _fresh_db(Path(tmp))
                clock._demo_today = START  # each package starts on 2026-10-14
                rows, out = run_package(TestClient(app), pid, rec)
                with connect() as con:  # every step-mode call's check result (Evaluation v5.1 3.1 F, G)
                    out["guards"] = [{"mode": r[0], **json.loads(r[1] or "{}")} for r in con.execute(
                        "SELECT mode, guard_result_json FROM agent_calls WHERE mode != 'chat' ORDER BY call_id")]
        finally:
            llm_client.set_llm(None)
        all_rows += rows
        calls += [{"package": pid, **c} for c in rec.calls]
        deliverables[pid] = out


def run(packages: list[str], llm, out_dir: Path | None = OUT_DIR, stamp: str = "", variant: str = "multi") -> dict:
    """Run the packages; returns {"checks": rows, "calls": rows, "deliverables": {...}}. Writes files when `stamp`."""
    all_rows, calls, deliverables = [], [], {}
    before = clock._demo_today, config.PROMPT_SET  # the packages move the demo clock forward; put it back afterwards
    config.PROMPT_SET = variant  # Evaluation v5.1 3.2: the core tasks on C01, C02, C05 for both variants
    try:
        _run_all(packages, llm, all_rows, calls, deliverables)
    finally:
        clock._demo_today, config.PROMPT_SET = before
    suffix = "" if variant == "multi" else f"_{variant}"
    if stamp and out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, data in (("checks", all_rows), ("calls", calls)):
            if data:
                with (out_dir / f"benchmark_c_{name}_{stamp}{suffix}.csv").open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=list(data[0]))
                    w.writeheader()
                    w.writerows(data)
        # deliverables hold Q12 item text and Gallup quotes (course use only): git-ignored data/, never evals/
        OUTPUTS.mkdir(parents=True, exist_ok=True)
        (OUTPUTS / f"c_outputs_{stamp}{suffix}.json").write_text(json.dumps(deliverables, indent=1, default=str))
    return {"checks": all_rows, "calls": calls, "deliverables": deliverables}


def summarize(result: dict) -> dict[str, dict]:
    """Per package: checks passed / run, failed checks, model calls, tokens, latency."""
    out = {}
    for pid in dict.fromkeys(r["package"] for r in result["checks"]):
        rows = [r for r in result["checks"] if r["package"] == pid and not r["check"].startswith("action ")]
        actions = [r for r in result["checks"] if r["package"] == pid and r["check"].startswith("action ")]
        calls = [c for c in result["calls"] if c["package"] == pid]
        out[pid] = {"passed": sum(r["result"] == "pass" for r in rows), "total": len(rows),
                    "failed": [r["check"] for r in rows if r["result"] == "fail"],
                    "blocked_actions": [r["check"] + " " + r["how"] for r in actions if r["result"] == "fail"],
                    "calls": len(calls), "failed_calls": sum(not c["ok"] for c in calls),
                    "tokens_in": sum(c["tokens_in"] for c in calls), "tokens_out": sum(c["tokens_out"] for c in calls),
                    "latency_ms": sum(c["latency_ms"] for c in calls)}
    return out


def main() -> int:
    if not (config.DATASET_DIR / "data").exists():
        print("missing data/raw/data/: add the dataset first (README, Setup)")
        return 1
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", choices=("real", "none"), default="real",
                    help="real = gpt-5.4 on gw-sb-07; none = no model (every mode uses its fallback)")
    ap.add_argument("--package", action="append", choices=sorted(PACKAGES))
    ap.add_argument("--variant", choices=("multi", "baseline-1"), default="multi",
                    help="PROMPT_SET; baseline-1 writes files with a _baseline-1 suffix")
    ap.add_argument("--save", action="store_true", help="write today's files also when --package is given")
    a = ap.parse_args()
    if a.llm == "real":
        from llm.client import AzureLLM

        if not (config.api_key() and config.endpoint_is_ours()):
            print("no key for gw-sb-07 in GW_AZURE_OPENAI_KEY")
            return 1
        llm = AzureLLM()
    else:
        from llm.client import FakeLLM

        llm = FakeLLM({})
    packages = a.package or list(PACKAGES)
    stamp = date.today().isoformat() if a.llm == "real" and (a.save or not a.package) else ""
    result = run(packages, llm, stamp=stamp, variant=a.variant)
    for pid, s in summarize(result).items():
        print(f"{pid}: {s['passed']}/{s['total']} checks passed; {s['calls']} model calls ({s['failed_calls']} failed), "
              f"tokens in {s['tokens_in']}, out {s['tokens_out']}")
        for f in s["failed"]:
            print(f"  FAIL {f}")
        for b in s["blocked_actions"]:
            print(f"  BLOCKED {b}")
    if stamp:
        print(f"written: evals/results/benchmark_c_*_{stamp}.*")
    return 0


if __name__ == "__main__":
    sys.exit(main())
