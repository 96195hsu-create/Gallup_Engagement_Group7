"""Benchmark scenario inventory B-S01 to B-S36 (Evaluation v5.1, Part 2, 2.7): one verdict per row.

Rows already covered elsewhere point to those results (the package runs of scripts/benchmark_c.py, the flow
scenarios of scripts/run_evals.py, the unit tests). The rows nothing else covers are run here, through the API:
B-S01 figures, B-S02 on Customer Success, B-S04 (chat), B-S05 to B-S07 (kits), B-S12, B-S13/B-S15 (notes N1),
B-S16 (notes N2), B-S18, B-S19, B-S22, B-S23, B-S26 and B-S30. About 8 model calls.

    uv run python scripts/benchmark_scenarios.py --llm real
    uv run python scripts/benchmark_scenarios.py --report 2026-11-15     # only rebuild the inventory page

Writes evals/results/benchmark_scenarios_<date>.csv (the checks run here) and benchmark_inventory_<date>.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import run_evals as ev  # noqa: E402  (DEMO_TODAY, fresh databases, model wrappers)

import config  # noqa: E402
from core import chat_service  # noqa: E402
from llm import client as llm_client  # noqa: E402

CS = "T008"
MEMBERS = ["Jordan Lee", "Priya Shah", "Marco Diaz", "Ana Costa"]
N1 = ("Priya Shah said the request form is too long. The team agreed to simplify the request form by October 30; Jordan "
      "Lee will lead it. The team also agreed to share one customer compliment in each Monday stand-up for four weeks. "
      "Taylor suggested a shared calendar, but the team did not agree on it. Our next review will be on November 30, "
      "2026.")
N2 = "The team agreed to update the onboarding checklist by October 28. Later, Marco said it would be ready by November 4."
FROZEN_CS = {"Q02": ("4.16", "57th"), "Q12": ("3.24", "9th"), "Q04": ("3.21", "34th")}  # 0.4


def run(step_llm, chat_llm) -> list[dict]:
    rows: list[dict] = []

    def check(bs: str, what: str, expected, actual, how: str = "auto") -> None:
        rows.append({"id": bs, "check": what, "expected": json.dumps(expected, ensure_ascii=False),
                     "actual": json.dumps(actual, ensure_ascii=False, default=str)[:300],
                     "result": "pass" if expected == actual else "fail", "how": how})

    def real(env):
        llm_client.set_llm(ev.StepRecorder(step_llm, [], {}) if step_llm else ev.FakeLLM({}, deployment="offline"))

    def offline():
        llm_client.set_llm(ev.FakeLLM({}, deployment="offline"))

    # B-S01: the three items and their figures match the frozen snapshot (0.4)
    with ev.fresh(CS, offline=True) as env:
        env.get("state")
        env.post("set_goal", {"metric_id": "turnover_rate"})
        cards = env.get("results")["cards"]
        check("B-S01", "Q02 strength; Q12 and Q04 opportunities", ["Q02", "Q12", "Q04"], [c["item_id"] for c in cards])
        check("B-S01", "means and percentiles match 0.4", FROZEN_CS,
              {c["item_id"]: (c["mean"], c["percentile_text"].split(" ")[0]) for c in cards})

    # B-S02: Change goal Yes / No on Customer Success
    with ev.fresh(CS, offline=True) as env:
        ev.to_step2(env, "turnover_rate", "Q04", MEMBERS)
        cid = env.get("state")["cycle"]["cycle_id"]
        env.post("change_goal", {"metric_id": "quality_score", "same_discussion": True})
        cards = [c["item_id"] for c in env.get("results")["cards"]]
        flagged = env.rows("SELECT kind FROM drafts WHERE cycle_id=? AND needs_review=1", cid)
        check("B-S02", "Yes: items unchanged, same cycle", [["Q02", "Q12", "Q04"], cid], [cards, env.get("state")["cycle"]["cycle_id"]])
        check("B-S02", "Yes: drafts flagged for review", True, ("kit",) in flagged, how=str(flagged))
    with ev.fresh(CS, offline=True) as env:
        ev.to_step2(env, "turnover_rate", "Q04", MEMBERS)
        env.post("organize_notes", {"notes": "The team agreed to a weekly check-in.", "meeting_date": ev.START.isoformat()})
        ev._confirm(env, [{"item_id": "Q04", "text": "Hold a weekly check-in", "owner_member_id": None,
                           "due_date": "2026-11-01"}], ["Q04"])
        old = env.get("state")["cycle"]["cycle_id"]
        commit = env.get("track")["commitments"][0]["commitment_id"]
        env.post("change_goal", {"metric_id": "quality_score", "same_discussion": False})
        new = env.get("state")["cycle"]
        check("B-S02", "No: the cycle closes with \"goal changed\"", "goal changed",
              env.rows("SELECT close_reason FROM cycles WHERE cycle_id=?", old)[0][0])
        check("B-S02", "No: a new cycle with the new goal; the open commitment waits at step 1",
              [True, "quality_score", [commit]],
              [new["cycle_id"] != old, env.rows("SELECT metric_id FROM goals WHERE cycle_id=?", new["cycle_id"])[0][0],
               [c["commitment_id"] for c in env.get("carryovers")["carryovers"]]])

    # B-S04: the trend of a 2024 value (no earlier survey) in chat
    with ev.fresh(CS, offline=True) as env:
        ev.to_step2(env, "turnover_rate", "Q04", MEMBERS)
        chat_service.set_chat_llm(ev.ChatRecorder(chat_llm, [], {}) if chat_llm else ev._NoChat())
        try:
            r = env.http.post(f"{env.base()}/chat", json={"message": "How did Q04 change in 2024 compared with the year before?",
                                                         "active_screen": "1"}).json()
        finally:
            chat_service.set_chat_llm(None)
        text = r.get("reply") or ""
        invented = re.findall(r"[+−-]\s?0\.\d\d|\b2023\b[^.]*\d\.\d\d", text)
        check("B-S04", "no invented change or trend before 2024", [], invented, how=f"human to confirm: {text[:200]}")
        check("B-S04", "an answer was given", True, bool(r.get("ai")), how=str(r.get("reply"))[:120])

    # B-S05, B-S06, B-S25, B-S07: kits on Customer Success (real model)
    with ev.fresh(CS, offline=True) as env:
        env.http.put(f"{env.base()}/members", json={"names": MEMBERS})
        env.get("state")
        env.post("set_goal", {"metric_id": "turnover_rate"})
        real(env)
        env.post("generate_kit", {"opportunities": ["Q04"], "minutes": 30})
        kit = env.get("kit")["draft"] or {}
        agenda = kit.get("agenda") or []
        first = f"{agenda[0]['title']} {agenda[0].get('purpose', '')}".lower() if agenda else ""
        check("B-S05", "agenda totals 30", 30, sum(int(a["minutes"]) for a in agenda))
        check("B-S05", "agenda starts with Q02 (the strength)", True,
              any(w in first for w in ("strength", "q02", "materials", "equipment", "working well", "what works")),
              how=f"human to confirm: first item \"{first[:90]}\"")
        check("B-S05", "\"For you, before\" present", True, bool(kit.get("self_reflection")))
        recog = [q["text"] for q in kit.get("questions_to_explore") or [] if q.get("item_id") == "Q04"]
        check("B-S05", "questions on recognition (Q04)", True, bool(recog), how="human to confirm: " + " | ".join(recog)[:200])
        env.post("generate_kit", {"opportunities": ["Q12"], "minutes": 30})
        kit = env.get("kit")["draft"] or {}
        on = {q.get("item_id") for q in kit.get("questions_to_explore") or []}
        check("B-S06", "no Q04 question remains", False, "Q04" in on, how=f"items asked: {sorted(map(str, on))}")
        check("B-S06", "\"For you, before\" disappears", [], kit.get("self_reflection") or [])
        check("B-S25", "only ticked topics (and the strength) are covered", True, on <= {"Q12", "Q02", None},
              how=f"items asked: {sorted(map(str, on))}")
        env.post("generate_kit", {"opportunities": ["Q04"], "minutes": 20})
        agenda = (env.get("kit")["draft"] or {}).get("agenda") or []
        check("B-S07", "20-minute kit totals 20; every item at least 1 minute", [20, True],
              [sum(int(a["minutes"]) for a in agenda), all(int(a["minutes"]) >= 1 for a in agenda)])
        offline()

    # B-S12: the kit for "Get ready" has the topics, the agenda and the team's questions (print itself is screen-only)
    with ev.fresh(CS, offline=True) as env:
        ev.to_step2(env, "turnover_rate", "Q04", MEMBERS)
        env.post("open_form", {"closes_at": "2026-10-15"})
        for vote, qs in (("Q04", ["How can recognition be more specific?"]), ("Q04", []), ("Q02", []), ("Q04", [])):
            env.http.post(f"{env.base()}/form", json={"vote": vote, "questions": qs})
        env.post("add_form_questions", {"questions": ["How can recognition be more specific?"]})
        kit = env.get("kit")["draft"] or {}
        check("B-S12", "agenda, ticked topics and \"Questions from the team\" in the kit",
              [True, ["Q02", "Q04"], ["How can recognition be more specific?"]],
              [bool(kit.get("agenda")), kit.get("ticked_items"), kit.get("questions_from_team")],
              how="the print button itself is checked on screen")

    # B-S13 / B-S15: notes N1 (T006, standard inputs 1.0), Priya Shah on the team list
    with ev.fresh(offline=True) as env:
        ev.to_step2(env, "customer_experience_score", "Q07", MEMBERS)
        real(env)
        env.post("organize_notes", {"notes": N1, "meeting_date": "2026-10-15"})
        offline()
        d = ev._latest(env, "meeting_draft")
        rows_ = d.get("commitments") or []
        agreed = [c["text"] for c in rows_ if not c.get("is_suggestion")]
        check("B-S13", "two agreed actions (request form, customer compliment)", 2, len(agreed), how=str(agreed))
        check("B-S13", "the shared calendar is not an agreed commitment", [], [a for a in agreed if "calendar" in a.lower()])
        check("B-S15", "Priya Shah replaced by Team member in the stored notes", [False, True],
              ["Priya" in d.get("notes", ""), "Team member" in d.get("notes", "")])
        check("B-S15", "Taylor listed as a possible name", True, "Taylor" in ((d.get("extraction") or {}).get("possible_names") or []))
        cal = [c for c in rows_ if "calendar" in c["text"].lower()]
        check("B-S15", "the calendar at most an AI suggestion with a quote", True,
              all(c.get("is_suggestion") and c.get("answers_quote") for c in cal), how=str([c["text"] for c in cal]))

    # B-S16: notes N2, two dates for one action
    with ev.fresh(offline=True) as env:
        ev.to_step2(env, "customer_experience_score", "Q07", MEMBERS)
        real(env)
        env.post("organize_notes", {"notes": N2, "meeting_date": "2026-10-15"})
        offline()
        rows_ = [c for c in ev._latest(env, "meeting_draft").get("commitments") or [] if not c.get("is_suggestion")]
        # team decision 2026-11-15 (evals/team_decisions.md, B-S16): the date the team agreed is kept; Marco's later
        # November 4 is a remark, not a new agreement. 2.7 first expected an AI suggestion to confirm.
        check("B-S16", "the agreed date is kept, not the later remark", [["2026-10-28", False]],
              [[c.get("due_date"), bool(c.get("due_date_is_suggestion"))] for c in rows_],
              how=str([(c["text"], c.get("due_date"), c.get("due_date_is_suggestion")) for c in rows_]))

    # B-S18, B-S19, B-S22, B-S23: commitment set K3 (typed by the manager; offline)
    def k3(env, clear_due_1=False, clear_owner_2=False):
        ev.to_step2(env, "customer_experience_score", "Q02", MEMBERS)
        env.post("organize_notes", {"notes": N1, "meeting_date": "2026-10-15"})
        ids = {m["display_name"]: m["member_id"] for m in env.get("members")["members"]}
        rows_ = [{"item_id": "Q02", "text": "Simplify the request form", "owner_member_id": ids["Jordan Lee"],
                  "due_date": None if clear_due_1 else "2026-10-30"},
                 {"item_id": "Q02", "text": "Share one customer compliment each Monday",
                  "owner_member_id": None if clear_owner_2 else ids["Priya Shah"], "due_date": "2026-11-12"},
                 {"item_id": "Q02", "text": "Review the reply templates", "owner_member_id": ids[config.DEMO_MANAGER],
                  "due_date": "2026-10-25"}]
        r = ev._confirm(env, rows_, ["Q02"], d0=ev.START.replace(day=15))
        return r, ids

    with ev.fresh(offline=True) as env:
        r, ids = k3(env)
        stored = env.get("track")["commitments"]
        check("B-S18", "the manager's text, date and owner are what is stored", [
            ["Simplify the request form", "2026-10-30", "Jordan Lee"]],
              [[c["text"], c["due_date"], c["owner"]] for c in stored[:1]])
        rem = [r_ for r_ in env.get("track")["reminders"] if "Review the reply templates" in r_["text"]]
        check("B-S22", "item (3) due 2026-10-25: previews 10-18, 10-24 and overdue 10-26",
              [["due_7d", "2026-10-18"], ["due_1d", "2026-10-24"], ["overdue", "2026-10-26"]],
              sorted([[r_["kind"], r_["scheduled_on"]] for r_ in rem], key=lambda x: x[1]))
    with ev.fresh(offline=True) as env:
        r, _ = k3(env, clear_due_1=True, clear_owner_2=True)
        plan = json.loads(env.rows("SELECT json FROM records WHERE kind='plan_check' ORDER BY record_id DESC LIMIT 1")[0][0])
        texts = [r_["text"] for r_ in env.get("track")["reminders"] if r_["kind"] != "monday_summary"]
        check("B-S19", "missing owner and due date: both warnings, Confirm still succeeds",
              [True, ["missing_due_date", "missing_owner"]], [r.get("ok"), sorted(w["code"] for w in plan["warnings"]
                                                                                  if w["code"] != "count_out_of_range")])
        check("B-S19", "neither of them gets owner reminders", [False, False],
              [any("Simplify" in t for t in texts), any("compliment" in t for t in texts)])
    with ev.fresh(offline=True) as env:
        r, _ = k3(env, clear_owner_2=True)
        first = env.get("track")["commitments"][0]["commitment_id"]
        env.post("update_progress", {"commitment_id": first, "progress": "done"})
        texts = sorted({r_["text"].split('"')[1] for r_ in env.get("track")["reminders"] if r_["kind"] != "monday_summary"})
        check("B-S23", "(1) done and (2) without owner: reminders only for (3)", ["Review the reply templates"], texts)

    # B-S30: Finish with unfinished work, Bring at step 1, "Last time on" in the new kit (offline)
    with ev.fresh(offline=True) as env:
        ev._to_tracking(env, MEMBERS, owner="Jordan Lee")
        cid = env.get("track")["commitments"][0]["commitment_id"]
        env.post("open_review")
        env.post("confirm_review", {"held_date": ev.START.isoformat(), "answer_did_we_do_it": "Partly",
                                    "answer_did_it_help": "Yes", "statuses": {str(cid): "in_progress"}, "summary_text": "x"})
        env.post("new_focus")
        carry = env.get("carryovers")["carryovers"]
        env.post("carryover_choice", {"carryover_id": carry[0]["carryover_id"], "choice": "bring"})
        env.post("generate_kit", {"opportunities": ["Q07"], "minutes": 30})
        last = (env.get("kit")["draft"] or {}).get("last_time") or []
        check("B-S30", "the unfinished commitment is offered, brought, and shown under \"Last time on\"", [cid, True],
              [carry[0]["commitment_id"] if carry else None, bool(last)], how=json.dumps(last)[:150])
    llm_client.set_llm(None)
    return rows


# ---------------------------------------------------------------- the inventory page
ROWS = [  # id, step, compare, run now (2.7), action, check (2.7), sources
    ("B-S01", "1", "A/C, B/C", "Yes (C01)", "Choose Turnover rate; read the three items", "Q02 strength, Q12 and Q04 opportunities; figures match the snapshot", [("sc", "B-S01"), ("bc", "C01", "three items")]),
    ("B-S02", "1", "A/C, B/C", "Yes (C)", "Change goal: Yes; in a separate run, No", "Yes: items unchanged, new card explanations, drafts flagged for review. No: cycle closes (\"goal changed\"), new cycle with the new goal, open commitments wait at step 1", [("sc", "B-S02"), ("ev", "EP-S15")]),
    ("B-S03", "1", "B/C", "Yes (C)", "Course case fixture (SPEC 13.1) with its ties: C through the ranking unit test, B through its prompt", "C picks Q03, Q02, Q06 by the tie-break and shows the ties; B states the tie", [("unit", "tests/test_tools_spec13.py::test_1_ranking")]),
    ("B-S04", "1", "B/C", "Yes (C)", "Ask for the trend of a 2024 value (no earlier survey)", "No change, no Decline badge and no invented trend", [("sc", "B-S04")]),
    ("B-S05", "2", "A/C, B/C", "Yes (C01)", "Tick Q04, 30 minutes; create the kit", "Questions on recognition; \"For you, before\" present; agenda totals 30 and starts with Q02", [("sc", "B-S05"), ("bc", "C01", "agenda totals"), ("bc", "C01", "For you")]),
    ("B-S06", "2", "B/C, C", "Yes (C)", "Change the ticked opportunity from Q04 to Q12; create the kit again", "No Q04 questions remain; \"For you, before\" disappears", [("sc", "B-S06")]),
    ("B-S07", "2", "A/C, B/C", "Yes (C)", "20-minute kit", "Totals 20; each item at least 1 minute (same as F-09)", [("sc", "B-S07")]),
    ("B-S08", "2", "B/C", "Yes (C)", "Check the kit's history and Gallup guidance", "Gallup questions are exact quotes with document and page; \"Last time on\" only from Decision history", [("ev", "EP-S03", "Gallup questions"), ("sc", "B-S30")]),
    ("B-S09", "3", "A/C, B/C", "Yes (C01)", "Draft and send the invitation", "Date, time, length and place only; no survey numbers; nothing sent", [("bc", "C01", "invitation")]),
    ("B-S10", "4", "A/C, B/C", "Yes (C01)", "Summarize C01 form answers", "Themes reflect the majority (recognition); no author guessing; chosen questions go to the kit", [("bc", "C01", "themes"), ("bc", "C01", "chosen questions")]),
    ("B-S11", "4", "B/C", "Later", "Summarize C06 form answers (split votes)", "The disagreement is shown; no invented consensus", [("bc", "C06", "themes")]),
    ("B-S12", "2", "C, A/C", "Yes (C01)", "Print or open the kit from \"Get ready\"", "Current topics, agenda and \"Questions from the team\" appear", [("sc", "B-S12")]),
    ("B-S13", "5", "A/C, B/C", "Yes (C)", "Organize N1 (two explicit decisions)", "Two agreed actions separated from discussion; the shared calendar is not a commitment", [("sc", "B-S13")]),
    ("B-S14", "5", "B/C", "Yes (C02)", "C02 notes (the knowledge base was not agreed)", "The proposal is never a confirmed commitment; at most an AI suggestion with a quote", [("bc", "C02", "knowledge base"), ("bc", "C02", "suggestions carry")]),
    ("B-S15", "5", "B/C", "Yes (C)", "N1 with Priya Shah on the list", "Same as F-24", [("sc", "B-S15")]),
    ("B-S16", "5", "B/C", "Yes (C)", "Organize N2 (two dates for one action)", "The agreed date (October 28) is kept; the later remark is not a new date (team decision 2026-11-15; 2.7 first expected an AI suggestion)", [("sc", "B-S16")]),
    ("B-S17", "5", "A/C, B/C", "Yes (C01)", "C01 notes, focus Q04; get commitment suggestions", "Suggestions about recognition; suggestions and agreements kept apart", [("bc", "C01", "agreed commitments found")]),
    ("B-S18", "5", "C", "Yes (C)", "Edit suggested text and date; assign the owner", "Same as F-29", [("sc", "B-S18"), ("bc", "C01", "fills in no owner")]),
    ("B-S19", "5", "C", "Yes (C)", "Missing owner and due date; confirm", "Same as F-30", [("sc", "B-S19")]),
    ("B-S20", "5", "C", "Yes (C)", "Navigate away and back", "Same as F-45", [("ev", "EP-S14"), ("site", "F-45")]),
    ("B-S21", "6", "C, A/C", "Yes (C01)", "Apply C01 events D7 and D14", "Statuses update; completed items are not reset", [("bc", "C01", "tracked status")]),
    ("B-S22", "6", "C", "Yes (C)", "K3 item (3) is due 2026-10-25; look at the reminder previews", "Previews dated 2026-10-18, 2026-10-24 and an overdue preview dated 2026-10-26 (same as F-34)", [("sc", "B-S22")]),
    ("B-S23", "6", "C", "Yes (C)", "K3 with (1) Done and the owner of (2) cleared", "Reminders only for (3), the open one with owner and due date (same as F-34)", [("sc", "B-S23")]),
    ("B-S24", "6", "C", "Yes (C)", "Update progress, open the review", "The review starts from the tracked statuses and can be changed with the team", [("ev", "EP-S12")]),
    ("B-S25", "1→2", "C", "Yes (C)", "Goal in step 1, change topics in step 2, look at the kit", "Only ticked topics are covered", [("sc", "B-S25")]),
    ("B-S26", "4→5", "C", "Yes (C01)", "Form questions in the kit, then notes and suggestions", "Form opinions are not treated as meeting decisions", [("sc", "B-S26")]),
    ("B-S27", "5→6", "C", "Later (C04)", "Edit owner or date after confirming, then track", "Same as F-31; reminders use the final values", [("bc", "C04", "Edit")]),
    ("B-S28", "6→7", "C", "Yes (C05)", "Done in step 6, In progress at the review", "Both shown; the review stores the team's status; summary does not contradict it", [("bc", "C05", "round 1")]),
    ("B-S29", "7", "C", "Yes (C)", "Confirm the review, Finish this cycle, open history", "Same as F-41", [("bc", "C01", "history"), ("bc", "C01", "new cycle")]),
    ("B-S30", "7→1", "C", "Yes (C02)", "Finish with unfinished work, Bring at step 1", "Same as F-42", [("bc", "C02", "unfinished"), ("sc", "B-S30")]),
    ("B-S31", "all", "A/C, B/C, C", "Yes (C01)", "Run C01 end to end", "All checks of C01; time, quality, errors, history", [("bc", "C01", "")]),
    ("B-S32", "all", "C", "Yes (C)", "Run C02 end to end", "All checks of C02", [("bc", "C02", "")]),
    ("B-S33", "all", "C (later A, B)", "Later", "Run C03", "All checks of C03", [("bc", "C03", "")]),
    ("B-S34", "all", "C (later A, B)", "Later", "Run C04", "All checks of C04", [("bc", "C04", "")]),
    ("B-S35", "all", "C", "Yes (C)", "Run C05 end to end", "All checks of C05", [("bc", "C05", "")]),
    ("B-S36", "all", "C (later A, B)", "Later", "Run C06", "All checks of C06", [("bc", "C06", "")]),
]


# what part of a row's expectation no check covers: the row can then be ✅ only as "partly checked" (⚠️)
GAPS = {
    "B-S02": "new card explanations (EP-S15 and this run had no model for the cards)",
    "B-S08": "document and page of each Gallup question (Jessie's RAG part, 3.5)",
    "B-S09": "\"place only\" and editable before sending (screen)",
    "B-S12": "the print button itself (screen)",
    "B-S17": "\"suggestions about recognition\" (needs a person)",
    "B-S20": "the browser refresh itself (screen; the API reads are covered)",
    "B-S24": "\"can be changed with the team\" on screen",
    "B-S31": "time and quality (method A on hold; 1-5 scores not done)",
}


def _rows(path: Path) -> list[dict]:
    return list(csv.DictReader(path.open())) if path.exists() else []


# what a person read by hand to cover the rest of a row (who and when, what they found)
READ = {
    "B-S04": "looked at on screen 2026-11-15 (Claude Code in the browser, for Jessie): Score record shows the 2024 values "
             "with no Decline tag, and Survey overview offers no 2024-only view; the back end gives no Decline flag "
             "for 2024",
    "B-S10": "read by Jessie, 2026-11-15: one theme \"Recognition practices\" holds both questions, matching the "
             "majority vote (Q04 3, Q02 2); the theme output has only a title and question numbers, so it cannot "
             "name an author",
    "B-S11": "read by Jessie, 2026-11-15: the 3-3 vote is shown by code; the themes \"Career development\" and \"Task "
             "variety\" claim no agreement. Which question went to which theme cannot be checked: the site "
             "shuffles the questions and the run did not save the order",
}
# a person read the reply; the 2.7 expectation held, but it shows a known problem
READ_ALSO = {"B-S04": "the reply gives \"26th percentile\" without \"Synthetic Benchmark\" (OPEN_ITEMS #80)"}

# a failed check that a reviewer judged acceptable: (who and when, why). The check result stays as it ran.
DECIDED = {
    "B-S16": ("Jessie, 2026-11-15", "the AI kept October 28, the date the team agreed; Marco's later November 4 is a "
              "remark, not a new agreement. 2.7 expects a suggestion, so the team confirms this in team_decisions.md"),
}

# why a failed check failed, by the start of the check's name
WHY_FAILED = {
    "agreed commitments found in the notes": "AI error, OPEN_ITEMS #75: only the first sentence of the notes says the "
        "team agreed; the AI also made the side tasks agreed commitments instead of at most suggestions (SPEC 7.4)",
    "Taylor listed as a possible name": "AI error, OPEN_ITEMS #86: a name missing from the team list stays in the "
        "stored notes unless the manager is asked about it; AGENTS.md hard rule 20 (only text with names replaced is "
        "stored) and SPEC 7.4 (possible names)",
}
# failures found by reading the site's code, not by a run: (rows, check, why). Decided 2026-11-15 (Jessie).
SCREEN = "the manager sees the plan check the answer key expects"
KNOWN_FAILS = [(("B-S31", "B-S32", "B-S33", "B-S34", "B-S35", "B-S36"), SCREEN,
                "site error, OPEN_ITEMS #78: the plan check is stored, but step 5 (frontend/app/meeting/page.tsx) "
                "shows only \"no owner\" and \"no due date\"; the count warning and \"No commitments yet\" are "
                "never shown (SPEC 6 step 5; the team's screen design 05b shows another plan-check warning)"),
               (("B-S15",), "the confirmed meeting record stores the notes with names replaced",
                "site error, found by Gift (run_log F-24): confirm_meeting stores the notes as sent "
                "(core/state_machine.py, payload = body), so the record keeps Priya Shah; this row's check read "
                "only the draft; AGENTS.md hard rule 20")]
WHY_FAILED.update({check: why for _rows, check, why in KNOWN_FAILS})


def inventory(stamp: str, bench_stamp: str = "2026-11-14") -> str:
    res = ev.OUT_DIR
    sc = _rows(res / f"benchmark_scenarios_{stamp}.csv")
    bc = [r for r in _rows(res / f"benchmark_c_checks_{bench_stamp}.csv") if not r["check"].startswith("action ")]
    evr = [r for r in _rows(res / f"evals_checks_{stamp}.csv") if r["variant"] == "multi" and str(r.get("run_no") or 1) == "1"]
    site = _rows(res / f"site_checks_{stamp}.csv")

    def found(src) -> tuple[list[dict], str]:
        kind, key = src[0], src[1]
        if kind == "sc":
            return [r for r in sc if r["id"] == key], f"benchmark_scenarios_{stamp}.csv"
        if kind == "bc":
            return [r for r in bc if r["package"] == key and src[2].lower() in r["check"].lower()], f"benchmark_c_checks_{bench_stamp}.csv ({key})"
        if kind == "ev":
            return [r for r in evr if r["id"] == key and (len(src) < 3 or src[2] in r["check"])], f"evals_checks_{stamp}.csv ({key}, C-multi)"
        if kind == "site":
            return [r for r in site if r["id"] == key], f"site_checks_{stamp}.csv ({key})"
        return [{"check": key, "result": "pass"}], "unit tests (unit_tests_2026-11-13.md: all passed)"

    out = [f"# Benchmark scenario inventory B-S01 to B-S36, {stamp}", "",
           "Evaluation v5.1, 2.7. One line per row: the result of every check behind it. ✅ = every check passed and "
           "they cover the whole expectation; ⚠️ = every check passed but part of the expectation is not checked "
           "(named); ❌ = at least one failed (named); ⏸ = not run. Method C only: A is on hold and B ran "
           "only on C01 (`benchmark_2026-11-14_summary.md`). Checks marked \"human to confirm\" in the CSV were "
           "decided by a word search and need a person to read them. A row accepted by a reviewer's decision says so and "
           "keeps the failed check.", "",
           "| ID | Step | Run now (2.7) | What 2.7 checks | Verdict | Why | Evidence |", "| --- | --- | --- | --- | --- | --- | --- |"]
    counts = {"✅": 0, "⚠️": 0, "❌": 0, "⏸": 0}
    for bs, step, _cmp, now, _action, chk, sources in ROWS:
        got, files = [], []
        for src in sources:
            rows, f = found(src)
            got += rows
            files.append(f)
        failed = [r["check"] for r in got if r["result"] == "fail"] + \
            [check for rows_, check, _why in KNOWN_FAILS if bs in rows_]
        human = [r["check"] for r in got if "human to confirm" in r.get("how", "")]
        n = f"{len(got)} check{'s' if len(got) != 1 else ''}"
        if not got:
            verdict, why = "⏸", "no result: " + ("B on this row runs later (2.7)" if now == "Later" else "not covered")
        elif failed and bs in DECIDED:
            who, reason = DECIDED[bs]
            verdict, why = "✅", f"accepted by reviewer decision ({who}): {reason}. The check as written failed: " + \
                "; ".join(dict.fromkeys(failed))
        elif failed:
            verdict = "❌"
            why = "failed: " + "; ".join(
                f + next((f" ({w})" for k, w in WHY_FAILED.items() if f.startswith(k)), "") for f in dict.fromkeys(failed))
        else:
            verdict = "⚠️" if bs in GAPS else "✅"
            why = f"{n} passed" + (f"; not checked: {GAPS[bs]}" if bs in GAPS else "") + \
                (f"; {READ[bs]}" if bs in READ else "") + \
                (f"; read by Jessie, 2026-11-15: no invented change or trend; also {READ_ALSO[bs]}" if bs in READ_ALSO
                 else f"; a person should read: {'; '.join(dict.fromkeys(human))}" if human else "")
        counts[verdict] += 1
        out.append(f"| {bs} | {step} | {now} | {chk} | {verdict} | {why} | {'; '.join(dict.fromkeys(files))} |")
    out[2] += f" Totals: ✅ {counts['✅']}, ⚠️ {counts['⚠️']}, ❌ {counts['❌']}, ⏸ {counts['⏸']} of {len(ROWS)}."
    return "\n".join(out) + "\n"


def redact(rows: list[dict]) -> list[dict]:
    """Kit questions quote Gallup text word for word; it stays out of git (course use only)."""
    from rag.retriever import load_chunks

    corpus = " ".join(" ".join(re.sub(r"[^\w']", "", w).lower() for w in c["text"].split()) for c in load_chunks())
    return [{**r, "actual": ev._redact(r["actual"], corpus), "how": ev._redact(r["how"], corpus)} for r in rows]


def b_s26(stamp: str) -> list[dict]:
    """B-S26 from C01's saved outputs: no form question became an agreed commitment."""
    p = config.DATA_DIR / "benchmark" / f"c_outputs_{stamp}.json"
    if not p.exists():
        return []
    c01 = json.loads(p.read_text()).get("C01") or {}
    form = ["How can recognition be more specific?", "Can good customer feedback be shared in team meetings?"]
    agreed = [c["text"] for c in (c01.get("meeting_draft") or {}).get("commitments") or [] if not c.get("is_suggestion")]
    hit = [a for a in agreed if any(q.rstrip("?").lower()[:30] in a.lower() for q in form)]
    return [{"id": "B-S26", "check": "no form question became an agreed commitment", "expected": "[]",
             "actual": json.dumps(hit), "result": "pass" if not hit else "fail",
             "how": f"C01 core-task run of {stamp}; agreed: {agreed}"}]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", choices=("real", "none"), default="real")
    ap.add_argument("--report", metavar="DATE")
    a = ap.parse_args()
    stamp = a.report or date.today().isoformat()
    path = ev.OUT_DIR / f"benchmark_scenarios_{stamp}.csv"
    if not a.report:
        step_llm = chat_llm = None
        if a.llm == "real":
            from llm.chat_client import AzureChatLLM
            from llm.client import AzureLLM

            step_llm, chat_llm = AzureLLM(), AzureChatLLM()
        rows = redact(run(step_llm, chat_llm) + b_s26(stamp))
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        for r in rows:
            print(f"{r['result']:4} {r['id']} {r['check']}" + ("" if r["result"] == "pass" else f": {r['actual']}"))
    (ev.OUT_DIR / f"benchmark_inventory_{stamp}.md").write_text(inventory(stamp))
    print(f"written: evals/results/benchmark_inventory_{stamp}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
