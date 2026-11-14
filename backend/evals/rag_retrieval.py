"""RAG retrieval check (Evaluation v5.1, section 3.5: M-08, M-09, M-10). Code only: no model call, no key.

Run from backend/:
    uv run python evals/rag_retrieval.py                 # M-08, M-09, and a relevance sheet for M-10
    uv run python evals/rag_retrieval.py --score <sheet>  # M-10 Precision@3 once two people filled in the sheet

It calls the app's own retriever exactly as the agents do:
- cards and kit (SPEC 7.2, 7.3): search(query=<item text>, item_id=<id>, k=3);
- kit agenda: search("state of the team conversation agenda", doc="d03", k=2);
- chat (search_gallup_docs): rag.qa_service.retrieve_evidence(question, k=3).

Outputs:
- backend/evals/results/rag_retrieval.csv (tracked; each run replaces it, git keeps the history): ids, counts and passage ids only. No Gallup text, because
  item text and passages are Gallup content (course use only) and must not go into git.
- data/eval/rag_relevance_<date>.csv (git-ignored): the same queries with the passage text, for two people to label
  relevant (1) or not relevant (0) in rater_1 and rater_2.
"""

from __future__ import annotations

import argparse
import csv
import sqlite3
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # backend/

import config  # noqa: E402
from rag import retriever  # noqa: E402
from rag.qa_service import retrieve_evidence  # noqa: E402

K = 3  # RAG_K_CARD = RAG_K_KIT_ITEM = RAG_K_CHAT = 3 (SPEC 2.4)
M08_TARGET = retriever.MIN_ITEM_PASSAGES  # at least 2 passages per item before the fallback
M10_TARGET = 0.6

# Five chat questions about Gallup material (Evaluation v5.1, 3.5). Proposed test inputs; the team may replace them.
CHAT_QUESTIONS = [
    ("C1", "How can I make sure my team's opinions count?"),
    ("C2", "What does Gallup suggest for helping people learn and grow at work?"),
    ("C3", "How should I open the State of the Team conversation?"),
    ("C4", "What are the signs of an effective team conversation?"),
    ("C5", "Why are basic needs the foundation of engagement?"),
]

RESULTS_DIR = Path(__file__).resolve().parent / "results"
SHEET_DIR = config.DATA_DIR / "eval"


def item_texts() -> dict[str, str]:
    con = sqlite3.connect(f"file:{config.APP_DB}?mode=ro", uri=True)
    rows = con.execute("SELECT item_id, text FROM items WHERE item_id BETWEEN 'Q01' AND 'Q12' ORDER BY item_id")
    return {item_id: text for item_id, text in rows}


def run() -> None:
    chunks = retriever.load_chunks()
    if not chunks:
        sys.exit("No Gallup passages: backend/rag/chunks.jsonl is missing or empty. Put the PDFs in "
                 "backend/rag/sources/ and start the back end once (or run rag/ingest.py), then run this again.")
    today = date.today().isoformat()
    texts = item_texts()
    tracked, sheet = [], []

    for item_id, text in texts.items():
        before = retriever._ranked(text, item_id, None, None, K)  # the item filter alone, before the fallback
        final = retriever.search(text, item_id=item_id, k=K)
        fallback = len(before) < M08_TARGET
        tracked.append({"query_id": item_id, "kind": "item (cards, kit)", "passages_before_fallback": len(before),
                        "m08_pass": "yes" if not fallback else "no", "fallback_used": "yes" if fallback else "no",
                        "passages_returned": len(final),
                        "chunk_ids": " ".join(p["chunk_id"] for p in final)})
        sheet += [(item_id, text, rank, p) for rank, p in enumerate(final, start=1)]

    agenda = retriever.search("state of the team conversation agenda", doc="d03", k=2)
    tracked.append({"query_id": "AGENDA", "kind": "kit agenda (d03, k=2)", "passages_before_fallback": "",
                    "m08_pass": "", "fallback_used": "", "passages_returned": len(agenda),
                    "chunk_ids": " ".join(p["chunk_id"] for p in agenda)})

    for qid, question in CHAT_QUESTIONS:
        found = retrieve_evidence(question, k=K)
        tracked.append({"query_id": qid, "kind": "chat", "passages_before_fallback": "", "m08_pass": "",
                        "fallback_used": "", "passages_returned": len(found),
                        "chunk_ids": " ".join(p["chunk_id"] for p in found)})
        sheet += [(qid, question, rank, p) for rank, p in enumerate(found, start=1)]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / "rag_retrieval.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tracked[0]))
        w.writeheader()
        w.writerows(tracked)

    SHEET_DIR.mkdir(parents=True, exist_ok=True)
    labels = SHEET_DIR / f"rag_relevance_{today}.csv"
    with labels.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["query_id", "query", "rank", "chunk_id", "doc", "page", "score", "passage", "rater_1", "rater_2"])
        for qid, query, rank, p in sheet:
            w.writerow([qid, query, rank, p["chunk_id"], p.get("doc"), p.get("page_or_section"), p.get("score"),
                        p.get("text", ""), "", ""])

    items = [r for r in tracked if r["kind"].startswith("item")]
    passed = sum(r["m08_pass"] == "yes" for r in items)
    print(f"Passages in the index: {len(chunks)}")
    print(f"M-08 Passages per item: {passed} of {len(items)} items have at least {M08_TARGET} before the fallback")
    print(f"M-09 Fallback use: {len(items) - passed} items "
          f"({', '.join(r['query_id'] for r in items if r['fallback_used'] == 'yes') or 'none'})")
    print(f"Kit agenda passages (d03): {len(agenda)}")
    print(f"Results: {out}")
    print(f"M-10 sheet for two raters (git-ignored): {labels}")


def score(path: Path) -> None:
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    def val(v: str) -> int | None:
        return {"1": 1, "0": 0}.get((v or "").strip())
    r1, r2 = [val(r["rater_1"]) for r in rows], [val(r["rater_2"]) for r in rows]
    missing = sum(a is None or b is None for a, b in zip(r1, r2))
    if missing:
        sys.exit(f"{missing} rows still need a 1 or 0 from both raters.")
    n = len(rows)
    agree = sum(a == b for a, b in zip(r1, r2))
    p1, p2 = sum(r1) / n, sum(r2) / n
    both = sum(a and b for a, b in zip(r1, r2)) / n  # relevant only when both raters say so
    pe = p1 * p2 + (1 - p1) * (1 - p2)
    kappa = (agree / n - pe) / (1 - pe) if pe < 1 else 1.0
    print(f"Passages labelled: {n} over {len({r['query_id'] for r in rows})} queries")
    print(f"Precision@3, rater 1: {p1:.2f} · rater 2: {p2:.2f} · both say relevant: {both:.2f} (target {M10_TARGET})")
    print(f"Agreement: {agree}/{n} ({agree / n:.0%}), Cohen's kappa {kappa:.2f}")
    print(f"M-10 met: {'yes' if both >= M10_TARGET else 'no'} (counted on 'both say relevant')")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--score", type=Path, help="a filled-in relevance sheet")
    args = parser.parse_args()
    score(args.score) if args.score else run()
