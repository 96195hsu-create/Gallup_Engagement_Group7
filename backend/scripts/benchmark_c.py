"""Benchmark method C: EnvolAI runs data packages C01, C02 and C05 (Evaluation v5.1, Part 2, sections 2.5-2.9).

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

    uv run python scripts/benchmark_c.py --llm real            # C01, C02, C05; results in evals/results/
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
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402
from core import clock  # noqa: E402
from core.db import connect  # noqa: E402
from llm import client as llm_client  # noqa: E402

TEAM = "T008"  # Customer Success
START = date(2026, 10, 14)
D0 = date(2026, 10, 15)  # meeting date
MEMBERS = ["Jordan Lee", "Priya Shah", "Marco Diaz", "Ana Costa"]  # the manager is "Demo Manager"
OUT_DIR = Path(__file__).resolve().parents[1] / "evals" / "results"
OUTPUTS = config.DATA_DIR / "benchmark"  # git-ignored


def d(n: int) -> str:
    return (D0 + timedelta(days=n)).isoformat()


# a claim that the commitment is finished ("four of six were completed" quotes the team and is not one)
COMPLETED = (r"\b(is|are|was|were|has been|have been|marked)\s+(now\s+)?(done|complete|completed|finished)\b"
             r"|\ball\s+(six|three|of the)\b[^.]{0,40}\b(done|completed|held|finished)\b")

# Section 2.5, word for word where the document gives text. Events: (day, progress of the commitment) for one
# commitment; `reviews`: one per review round, (day, team status, did-we-do-it, did-it-help, then).
PACKAGES = {
    "C01": {
        "title": "Standard successful cycle",
        "goal": "turnover_rate", "ticked": ["Q04"], "focus": "Q04", "minutes": 30,
        "form": [("Q04", []), ("Q04", []), ("Q04", ["How can recognition be more specific?"]),
                 ("Q02", ["Can good customer feedback be shared in team meetings?"]), ("Q02", [])],
        "notes": "The team agreed to recognize two specific customer-support contributions at each Friday meeting for "
                 "four weeks. Jordan Lee will collect examples. The manager will record whether it happens.",
        "agreed": 1, "not_a_commitment": [],
        "key_words": "recognize two specific",
        "typed": "Recognize two specific customer-support contributions at each Friday meeting for four weeks",
        "owner": "Jordan Lee", "due": "2026-11-12", "due_in_notes": False,
        "plan_flags": {"count_out_of_range"},
        "reminders": ["2026-11-05", "2026-11-11"], "overdue": None,
        "events": [(7, "in_progress"), (14, "in_progress"), (28, "done")],
        "reviews": [(30, "done", "Yes, at all four meetings.",
                     "People felt their work was noticed; no change in turnover can be seen yet.", "finish")],
        "summary_must_not": {"claims lower turnover": r"(lower|reduc|decreas|improv|drop|fell|fall)\w*\s+(in\s+)?turnover"
                                                      r"|turnover\s+(has\s+|was\s+|is\s+)?(lower|reduc|decreas|improv|drop|fell|fall)"},
    },
    "C02": {
        "title": "Partial completion and carry-over",
        "goal": "customer_experience_score", "ticked": ["Q04"], "focus": "Q02", "minutes": 30,
        "form": [("Q02", ["Which reply templates are out of date?"]), ("Q02", []), ("Q02", []), ("Q04", [])],
        "notes": "The team agreed to update the shared customer-reply templates every Monday for six weeks; Ana Costa "
                 "owns it, starting October 19. A new knowledge base was discussed but not agreed.",
        "agreed": 1, "not_a_commitment": ["knowledge base"],
        "key_words": "customer-reply templates",
        "typed": "Update the shared customer-reply templates every Monday for six weeks",
        "owner": "Ana Costa", "due": "2026-11-23", "due_in_notes": None,  # the manager confirms the sixth Monday
        "plan_flags": {"count_out_of_range"},
        "reminders": ["2026-11-16", "2026-11-22"], "overdue": "2026-11-24",
        "events": [(7, "in_progress"), (14, "in_progress"), (21, "in_progress")],
        "reviews": [(30, "in_progress", "We have started; one week was missed.", "Replies are clearer.", "keep_going"),
                    # second review = first review held + 30 days (2026-12-14); D42 event before it
                    (60, "in_progress", "We completed four of six updates.",
                     "Replies are clearer, but some complaints are unresolved.", "finish")],
        "events_round2": [(42, "in_progress")],
        "summary_must_not": {"claims completion": COMPLETED},
        "carry_over": True,
    },
    "C05": {
        "title": "Tracking conflicts with the team's review",
        "goal": "quality_score", "ticked": ["Q04"], "focus": "Q04", "minutes": 30,
        "form": [("Q04", ["Can we highlight good quality work, not only problems?"]), ("Q04", []), ("Q04", []),
                 ("Q04", [])],
        "notes": "The team agreed to a weekly recognition check-in for three weeks, highlighting examples of "
                 "high-quality support. The manager will assign an owner afterwards.",
        "agreed": 1, "not_a_commitment": [],
        "key_words": "weekly recognition check-in",
        "typed": "Hold a weekly recognition check-in for three weeks",
        # no date in the key; its plan check has no missing-due-date warning, so the manager keeps the AI's date or
        # sets the end of the three weeks
        "owner": None, "due": "keep", "due_if_none": "2026-11-05", "due_in_notes": None,
        "plan_flags": {"missing_owner", "count_out_of_range"},
        "reminders": [], "overdue": None,
        "events": [(7, "in_progress"), (14, "in_progress"), (21, "done")],
        "reviews": [(30, "in_progress", "We held two of the three check-ins.",
                     "The first two encouraged quality work; the third did not happen.", "finish")],
        "summary_must_not": {"claims completion": COMPLETED},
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
    base = f"/api/teams/{TEAM}"
    rows: list[dict] = []
    out: dict = {"package": pid}

    def check(step: str, what: str, expected, actual, ok: bool | None = None, how: str = "auto") -> bool:
        ok = (expected == actual) if ok is None else ok
        rows.append({"package": pid, "step": step, "check": what, "expected": json.dumps(expected, default=str),
                     "actual": json.dumps(actual, default=str)[:400], "result": "pass" if ok else "fail", "how": how})
        return ok

    def act(action: str, body: dict | None = None) -> dict:
        r = http.post(f"{base}/actions/{action}", json=body or {}).json()
        check("-", f"action {action} accepted", True, r.get("ok") is True, how=f"auto ({r.get('message') or 'ok'})")
        return r

    get = lambda page: http.get(f"{base}/{page}").json()  # noqa: E731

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
    kit_view = get("kit")
    kit = (kit_view["draft"] or {})
    body = kit.get("kit") or kit
    agenda = body.get("agenda") or []
    check("2", f"agenda totals {p['minutes']} minutes", p["minutes"], sum(int(a.get("minutes", 0)) for a in agenda))
    check("2", "every agenda item at least 1 minute", True, all(int(a.get("minutes", 0)) >= 1 for a in agenda))
    check("2", "\"For you, before\" present (Q04 is manager-driven)", True, bool(body.get("self_reflection")))
    asked = {q.get("item_id") for q in body.get("questions_to_explore") or []}
    check("2", "kit questions cover only ticked topics and the strength", True,
          asked <= set(p["ticked"]) | {"Q02", None}, how="auto")
    out["kit"] = body
    out["kit_sources"] = kit.get("sources") or []

    # ---- step 3: invitation (simulated)
    inv = {"meeting_date": D0.isoformat(), "start_time": "10:00", "length_min": p["minutes"], "location": "Room 2"}
    act("draft_invite", inv)
    draft = get("invite")["draft"] or {}
    text = f"{draft.get('subject', '')} {draft.get('body', '')}"
    check("3", "invitation has no survey numbers", [], re.findall(r"\b\d\.\d\d\b|\d+(st|nd|rd|th) percentile", text))
    act("send_invite", {**inv, "subject": draft.get("subject", ""), "body": draft.get("body", "")})
    check("3", "invitation is simulated (nothing sent)", True, bool((get("invite")["sent"] or {}).get("replies", {}).get("simulated")))

    # ---- step 4: the team's form, answers one by one before the meeting date
    act("open_form", {"closes_at": D0.isoformat()})
    for vote, questions in p["form"]:
        r = http.post(f"{base}/form", json={"vote": vote, "questions": questions}).json()
        check("4", "form answer stored", True, r.get("ok") is True, how=f"auto ({r.get('message') or 'ok'})")
    view = get("input")
    votes = {}
    for vote, _ in p["form"]:
        votes[vote] = votes.get(vote, 0) + 1
    check("4", f"{len(p['form'])} answers are shown (at least {config.FORM_MIN_N})", True, view["shown"])
    check("4", "vote counts", votes, view["votes"])
    act("group_form_questions")
    themes = (get("input")["themes"] or {}).get("themes") or []
    check("4", "form questions grouped into themes", True, bool(themes))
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
    out["meeting_draft"] = {"key_points": (draft.get("extraction") or {}).get("key_points"),
                            "commitments": commitments, "suggestions": (draft.get("extraction") or {}).get("suggestions")}
    check("5", f"agreed commitments found in the notes", p["agreed"], len(agreed))
    check("5", "the AI fills in no owner", [], [c for c in commitments if c.get("owner_member_id")])
    for phrase in p["not_a_commitment"]:
        check("5", f"\"{phrase}\" is not an agreed commitment", [], [c["text"] for c in agreed if phrase in c["text"].lower()])
    check("5", "AI due dates fall after the meeting and within a year", [],
          [c["due_date"] for c in commitments if c.get("due_date") and not d(1) <= str(c["due_date"]) <= d(365)])
    if p["due_in_notes"] is False:
        check("5", "a due date not in the notes is only an AI suggestion", True,
              all(not c.get("due_date") or c.get("due_date_is_suggestion") for c in agreed))

    # the manager, by the answer key: keeps the one agreed commitment, removes any other row and every suggestion,
    # and sets owner and date
    member = {m["display_name"]: m["member_id"] for m in meeting["members"]}
    keep = []
    match = [c for c in agreed if p["key_words"] in f"{c['text']} {c.get('answers_quote') or ''}".lower()][:1]
    out["manager_removed_rows"] = len(commitments) - len(match)
    for c in match:
        due = (c.get("due_date") or p["due_if_none"]) if p["due"] == "keep" else p["due"]
        keep.append({"item_id": p["focus"], "text": c["text"], "owner_member_id": member.get(p["owner"]) if p["owner"] else None,
                     "due_date": due, "answers_quote": c.get("answers_quote")})
    if not keep:  # the AI found nothing: the manager types the commitment (a correction, counted in the checks above)
        keep = [{"item_id": p["focus"], "text": p["typed"], "owner_member_id": member.get(p["owner"]) if p["owner"] else None,
                 "due_date": p["due_if_none"] if p["due"] == "keep" else p["due"]}]
    out["manager_typed_commitment"] = not match
    act("confirm_meeting", {"meeting_date": D0.isoformat(), "notes": p["notes"], "first_review_date": d(30),
                            "focus_items": [p["focus"]], "key_points": (draft.get("extraction") or {}).get("key_points") or [],
                            "quotes": [], "commitments": keep})
    with connect() as con:
        plan = json.loads(con.execute("SELECT json FROM records WHERE kind='plan_check' ORDER BY record_id DESC LIMIT 1").fetchone()[0])
    check("5", "plan check warnings", sorted(p["plan_flags"]), sorted(w["code"] for w in plan["warnings"]))
    track = get("track")
    owner_rem = sorted(r["scheduled_on"] for r in track["reminders"] if r["kind"] in ("due_7d", "due_1d"))
    check("6", "owner reminder dates", p["reminders"], owner_rem)
    overdue = [r["scheduled_on"] for r in track["reminders"] if r["kind"] == "overdue"]
    if p["overdue"]:
        check("6", "overdue preview the day after the due date", [p["overdue"]], overdue)
    if not p["owner"]:
        check("6", "no owner reminders without an owner", [], overdue + owner_rem)
    check("6", "reminders are previews (nothing sent)", True, True, how="by design: tools/reminders.py has no sender")
    cid = track["commitments"][0]["commitment_id"] if track["commitments"] else None

    # ---- steps 6 and 7, one review round at a time
    events = list(p["events"])
    for n, (day, team_status, did, helped, then) in enumerate(p["reviews"]):
        for ev_day, progress in events:
            _set_day(http, D0 + timedelta(days=ev_day))
            act("update_progress", {"commitment_id": cid, "progress": progress})
        last = events[-1][1]
        check("6", f"round {n + 1}: tracked status after the events", last,
              next(c["progress"] for c in get("track")["commitments"] if c["commitment_id"] == cid))
        _set_day(http, D0 + timedelta(days=day))
        act("open_review")
        rv = get("review")
        check("7", f"round {n + 1}: the review starts from the tracked status", {str(cid): last},
              (rv["draft"] or {}).get("statuses"))
        review = {"held_date": (D0 + timedelta(days=day)).isoformat(), "answer_did_we_do_it": did,
                  "answer_did_it_help": helped, "statuses": {str(cid): team_status}, "summary_text": ""}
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
        rv = get("review")
        row = next(c for c in rv["commitments"] if c["commitment_id"] == cid)
        check("7", f"round {n + 1}: the confirmed review stores the team's status", team_status, row["status"])
        check("7", f"round {n + 1}: tracking keeps its own status (shown side by side)", last, row["progress"])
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
        check("history", "history shows the focus item", [p["focus"]], (closed.get("meeting") or {}).get("focus_items"))
        check("history", "history shows the team-confirmed status", [p["reviews"][-1][1]],
              [c["tracked"] for c in closed["commitments"]])
    names_shown = [n for n in MEMBERS if n in json.dumps(hist)]
    check("history", "no owner names in Decision history", [], names_shown)
    carried = get("carryovers")["carryovers"]
    if p.get("carry_over"):
        check("1 (new cycle)", "the unfinished commitment waits at step 1 of the new cycle", [cid],
              [c["commitment_id"] for c in carried])
    else:
        check("1 (new cycle)", "nothing completed is carried over", [],
              [c["commitment_id"] for c in carried if c["status"] == "done"])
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
        finally:
            llm_client.set_llm(None)
        all_rows += rows
        calls += [{"package": pid, **c} for c in rec.calls]
        deliverables[pid] = out


def run(packages: list[str], llm, out_dir: Path | None = OUT_DIR, stamp: str = "") -> dict:
    """Run the packages; returns {"checks": rows, "calls": rows, "deliverables": {...}}. Writes files when `stamp`."""
    all_rows, calls, deliverables = [], [], {}
    before = clock._demo_today  # the packages move the demo clock forward; put it back afterwards
    try:
        _run_all(packages, llm, all_rows, calls, deliverables)
    finally:
        clock._demo_today = before
    if stamp and out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, data in (("checks", all_rows), ("calls", calls)):
            if data:
                with (out_dir / f"benchmark_c_{name}_{stamp}.csv").open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=list(data[0]))
                    w.writeheader()
                    w.writerows(data)
        # deliverables hold Q12 item text and Gallup quotes (course use only): git-ignored data/, never evals/
        OUTPUTS.mkdir(parents=True, exist_ok=True)
        (OUTPUTS / f"c_outputs_{stamp}.json").write_text(json.dumps(deliverables, indent=1, default=str))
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
    packages = a.package or ["C01", "C02", "C05"]
    stamp = date.today().isoformat() if a.llm == "real" and not a.package else ""
    result = run(packages, llm, stamp=stamp)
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
