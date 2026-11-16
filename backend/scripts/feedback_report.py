"""What the managers' feedback and edits say about the AI (2026-11-16). No model call.

    uv run python scripts/feedback_report.py            # from backend/; reads data/app.db

Prints counts and writes two git-ignored files under data/eval/ (they hold team text, names already replaced):
- feedback_eval_candidates_<date>.json: every Bad. A chat answer comes with the question before it, so it can be
  added to evals/chat_eval_set.yaml with its expected behaviour; a draft comes with its kind and cycle.
- feedback_example_candidates_<date>.json: notes whose AI draft was rated Good and whose commitments the manager then
  confirmed, as (notes -> confirmed commitments). A person picks the clear ones and writes them, rephrased into
  invented notes, into the prompt's Examples section (never an evaluation package or question).

Manager edits are measured without any rating: for each confirmed meeting record, the AI draft's agreed commitments
against the ones confirmed (kept, removed, added). Many removals point at the notes prompt (#75).
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/

import config  # noqa: E402
from core.db import connect  # noqa: E402

OUT = config.DATA_DIR / "eval"


def _texts(rows) -> list[str]:
    return [str(c.get("text", "")).strip().lower() for c in rows or [] if str(c.get("text", "")).strip()]


def chat_downs(con) -> list[dict]:
    out = []
    for f in con.execute("SELECT * FROM feedback WHERE kind='chat' AND rating=-1 ORDER BY feedback_id"):
        answer = con.execute("SELECT team_id, text FROM chat_turns WHERE turn_id=?", (f["ref_id"],)).fetchone()
        question = con.execute("SELECT text FROM chat_turns WHERE team_id=? AND role='user' AND turn_id<? "
                               "ORDER BY turn_id DESC LIMIT 1", (answer["team_id"], f["ref_id"])).fetchone()
        out.append({"kind": "chat", "team_id": f["team_id"], "on": f["ts"], "question": question["text"] if question
                    else None, "answer": answer["text"], "note": f["note"]})
    return out


def draft_feedback(con, rating: int) -> list[dict]:
    return [{"kind": f["kind"], "team_id": f["team_id"], "cycle_id": f["cycle_id"], "draft_id": f["ref_id"],
             "on": f["ts"], "note": f["note"]}
            for f in con.execute("SELECT * FROM feedback WHERE kind!='chat' AND rating=? ORDER BY feedback_id", (rating,))]


def meeting_edits(con) -> list[dict]:
    """Per confirmed meeting record: the model draft's agreed commitments against the confirmed ones."""
    out = []
    for rec in con.execute("SELECT cycle_id, json FROM records WHERE kind='meeting' AND replaced_by IS NULL"):
        draft = con.execute("SELECT draft_id, json FROM drafts WHERE cycle_id=? AND kind='meeting_draft' AND source='model' "
                            "ORDER BY draft_id DESC LIMIT 1", (rec["cycle_id"],)).fetchone()
        if draft is None:
            continue
        proposed = _texts(c for c in json.loads(draft["json"]).get("commitments", []) if not c.get("is_suggestion"))
        confirmed = _texts(json.loads(rec["json"]).get("commitments"))
        out.append({"cycle_id": rec["cycle_id"], "draft_id": draft["draft_id"],
                    "kept": len(set(proposed) & set(confirmed)), "removed": sorted(set(proposed) - set(confirmed)),
                    "added": sorted(set(confirmed) - set(proposed)),
                    "notes": json.loads(rec["json"]).get("notes"), "confirmed": confirmed})
    return out


def main() -> None:
    with connect() as con:
        downs = chat_downs(con) + draft_feedback(con, -1)
        ups = draft_feedback(con, 1)
        fine = con.execute("SELECT COUNT(*) FROM feedback WHERE rating=0").fetchone()[0]
        edits = meeting_edits(con)
    liked = {(u["cycle_id"], u["draft_id"]) for u in ups if u["kind"] == "meeting_draft"}
    examples = [{"notes": e["notes"], "confirmed_commitments": e["confirmed"]} for e in edits
                if (e["cycle_id"], e["draft_id"]) in liked and not e["removed"] and e["notes"]]
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = date.today().isoformat()
    (OUT / f"feedback_eval_candidates_{stamp}.json").write_text(json.dumps(downs, indent=2, ensure_ascii=False))
    (OUT / f"feedback_example_candidates_{stamp}.json").write_text(json.dumps(examples, indent=2, ensure_ascii=False))
    removed = sum(len(e["removed"]) for e in edits)
    proposed = sum(e["kept"] + len(e["removed"]) for e in edits)
    print(f"Bad: {len(downs)} ({sum(d['kind'] == 'chat' for d in downs)} chat) -> evaluation candidates")
    print(f"Good: {len(ups)}; meeting drafts kept as they were and rated Good: {len(examples)} -> example candidates")
    print(f"Fine: {fine}")
    print(f"Confirmed meetings with an AI draft: {len(edits)}; AI agreed commitments removed by the manager: "
          f"{removed} of {proposed}; added by the manager: {sum(len(e['added']) for e in edits)}")
    print(f"Written (git-ignored): {OUT}/feedback_*_{stamp}.json")


if __name__ == "__main__":
    main()
