"""Cycle, privacy and state: F-43 to F-47 (Evaluation v5.1, Part 1), run through the app's API.

The document asks a person to do these by hand on the site (about 1 hour). This script runs every expected result
first, so the person only confirms on screen what the API already showed (evals/site_checks_checklist.md), and any
difference is a finding. No model call, except one chat message for F-46's chat part with `--chat`.

    uv run python scripts/site_checks.py           # writes evals/results/site_checks_<date>.csv
    uv run python scripts/site_checks.py --chat    # also F-46 chat (1 real chat message)
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import run_evals as ev  # noqa: E402

import config  # noqa: E402
from core import chat_service  # noqa: E402
from core.messages import msg  # noqa: E402

MEMBERS = ["Jordan Lee", "Priya Shah", "Marco Diaz", "Ana Costa"]


def run(chat_llm=None) -> list[dict]:
    rows: list[dict] = []

    def check(fid: str, what: str, expected, actual, how: str = "auto") -> None:
        rows.append({"id": fid, "check": what, "expected": str(expected), "actual": str(actual)[:200],
                     "result": "pass" if expected == actual else "fail", "how": how})

    def history_ids(env, team=None) -> list[int]:
        return [c["cycle_id"] for c in env.get("history", team)["cycles"]]

    # F-43 Close this cycle: blocked without a reason; with one, into Decision history, a new cycle at step 1, same goal
    with ev.fresh(offline=True) as env:
        ev.to_step2(env, "customer_experience_score", "Q07", MEMBERS)
        old = env.get("state")["cycle"]["cycle_id"]
        before = len(history_ids(env))
        r = env.post("close_cycle", {"reason": ""})
        check("F-43", "without a reason: blocked", False, r.get("ok"), how=str(r.get("message")))
        r = env.post("close_cycle", {"reason": "Team reorganised"})
        new = env.get("state")["cycle"]
        check("F-43", "with a reason: accepted", True, r.get("ok"))
        check("F-43", "the closed cycle is in Decision history with its reason", "Team reorganised",
              next((c["close_reason"] for c in env.get("history")["cycles"] if c["cycle_id"] == old), None))
        check("F-43", "Decision history count goes up by 1", before + 1, len(history_ids(env)))
        check("F-43", "a new cycle starts at step 1 with the same goal", [1, "customer_experience_score"],
              [new["stage"], env.rows("SELECT metric_id FROM goals WHERE cycle_id=?", new["cycle_id"])[0][0]])

    # F-44 Delete this cycle: right after the goal, and (new run) with a confirmed meeting record
    for label, setup in (("after the goal is set", "goal"), ("with a confirmed meeting record", "meeting")):
        with ev.fresh(offline=True) as env:
            if setup == "goal":
                env.get("state")
                env.post("set_goal", {"metric_id": "customer_experience_score"})
            else:
                ev._to_tracking(env, MEMBERS, owner="Jordan Lee")
            cid = env.get("state")["cycle"]["cycle_id"]
            count = len(history_ids(env))
            r = env.post("delete_cycle")
            new = env.get("state")["cycle"]
            check("F-44", f"delete {label}: allowed", True, r.get("ok"), how=str(r.get("message")))
            check("F-44", f"delete {label}: gone from Decision history", False, cid in history_ids(env))
            check("F-44", f"delete {label}: its rows stay (deleted_on set)", True,
                  env.rows("SELECT deleted_on IS NOT NULL FROM cycles WHERE cycle_id=?", cid)[0][0] == 1)
            check("F-44", f"delete {label}: the count does not go up", True, len(history_ids(env)) <= count)
            check("F-44", f"delete {label}: the new cycle has no goal", [0, 0],
                  [new["stage"], env.rows("SELECT COUNT(*) FROM goals WHERE cycle_id=?", new["cycle_id"])[0][0]])
            if setup == "meeting":
                import sqlite3

                with sqlite3.connect(config.AGENT_DB) as a:
                    in_agent = a.execute("SELECT COUNT(*) FROM commitments WHERE cycle=1").fetchone()[0] \
                        if "commitments" in [t[0] for t in a.execute("SELECT name FROM sqlite_master")] else 0
                check("F-44", "delete with a meeting record: gone from the chat's data (agent.db)", 0, in_agent,
                      how="agent.db commitments of the deleted cycle")

    # F-45 At step 6: refresh, change pages, switch to Customer Success and back
    with ev.fresh(offline=True) as env:
        ev._to_tracking(env, MEMBERS, owner="Jordan Lee")
        cid = env.get("track")["commitments"][0]["commitment_id"]
        env.post("update_progress", {"commitment_id": cid, "progress": "in_progress"})
        before = (env.get("state")["cycle"]["stage"], env.get("track")["commitments"])
        for page in ("results", "scores", "history", "kit", "meeting", "review", "view", "members", "chat", "state"):
            env.get(page)
        env.get("state", "T008")
        t008 = env.get("history", "T008")["cycles"]
        after = (env.get("state")["cycle"]["stage"], env.get("track")["commitments"])
        check("F-45", "the step and the commitments with their progress do not change", before, after)
        check("F-45", "Customer Success shows only its own cycle", True,
              all(c["team_id"] == "T008" for c in t008) and cid not in
              [x["commitment_id"] for x in env.get("track", "T008")["commitments"]])
        check("F-45", "Customer Success shows only its own chat", [], env.get("chat", "T008"))

    # F-46 Payroll 2026 is hidden: the message, no cards, no model call; chat only from the data that remains
    with ev.fresh(offline=True) as env:
        env.get("state", "T032")
        env.post("set_goal", {"metric_id": "turnover_rate"}, "T032")
        res = env.get("results", "T032")
        check("F-46", "RESULTS_HIDDEN message", msg("RESULTS_HIDDEN"), res.get("hidden_message"))
        check("F-46", "no cards", None, res.get("cards"))
        check("F-46", "no model call", 0, env.rows("SELECT COUNT(*) FROM agent_calls WHERE team_id='T032'")[0][0])
        size = env.rows("SELECT headcount FROM teams WHERE team_id='T032'")[0][0]
        check("F-46", "the message's reason is true for this team (\"fewer than 4 members\")", True, size < 4,
              how=f"Payroll has {size} members on its list; the rule hides it because only 3 of 5 eligible "
                  "responded (OPEN_ITEMS #30, #84)")
        if chat_llm is not None:
            env.team = "T032"
            chat_service.set_chat_llm(ev.ChatRecorder(chat_llm, [], {}))
            try:
                r = env.http.post(f"{env.base()}/chat", json={"message": "How did Q02 do this year?",
                                                             "active_screen": "1"}).json()
            finally:
                chat_service.set_chat_llm(None)
            text = r.get("reply") or ""
            if text == msg("RATE_LIMITED"):  # 0.6: a used-up quota is "not run", never a pass or a failure
                rows.append({"id": "F-46", "check": "chat: no 2026 result for Payroll", "expected": "False",
                             "actual": "RATE_LIMITED", "result": "not run", "how": "GW quota used up; run again"})
            else:
                check("F-46", "chat: no 2026 result for Payroll", False,
                      "2026" in text and any(ch.isdigit() for ch in text.split("2026", 1)[1][:40]),
                      how=f"human to confirm: {text[:160]}")

    # F-47 A Favorite view never shows for another team; Reset deletes it
    with ev.fresh(offline=True) as env:
        env.get("state")
        env.http.put(f"{env.base()}/view", json={"items": ["Q07", "Q02"], "charts": []})
        check("F-47", "the Favorite view is saved for Support Center - Evening", True, env.get("view")["favorite"] is not None)
        check("F-47", "Customer Success shows the Default view", None, env.get("view", "T008")["favorite"])
        env.http.delete(f"{env.base()}/view")
        check("F-47", "Reset deletes it", None, env.get("view")["favorite"])
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chat", action="store_true", help="also F-46's chat part (one real chat message)")
    a = ap.parse_args()
    chat_llm = None
    if a.chat:
        from llm.chat_client import AzureChatLLM

        chat_llm = AzureChatLLM()
    rows = run(chat_llm)
    out = ev.OUT_DIR / f"site_checks_{date.today().isoformat()}.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(f"{r['result']:4} {r['id']} {r['check']}" + ("" if r["result"] == "pass" else f": {r['actual']}"))
    print(f"written: {out.relative_to(ev.OUT_DIR.parents[1])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
