"""Evidence retrieval for Gallup questions in chat (SPEC 8.2 `search_gallup_docs`, SPEC 11).

`retrieve_evidence(question, k, item_id, level, doc)` is `search()` on the question, plus a second search for what
the question is about, merged with reciprocal rank fusion (RRF, constant 60). A passage both searches find comes first.
- Engagement hierarchy or levels: "Gallup employee engagement hierarchy", with the hierarchy overview allowed.
- A named level ("basic needs", "teamwork"): the question within that level.
- Running the team conversation (open, start, run, lead, prepare, agenda, steps): the Conversation Outline.
A question that names exactly one item ("What does Gallup say about Q07?") is searched with that item's filter, like
the cards and the kit. A question that names the team conversation ("How should I open the State of the Team
conversation?") is searched within the two handouts about it (d03, d04) with the rest of its words, by BM25 alone: the
name is in every passage of those handouts, so it says where to look, not which passage answers, and every passage
there has the same topic, so embeddings cannot tell them apart either. Any other question gets exactly
`search()`.

This module never calls a model: Gallup questions are answered by the Orchestrator chat (SPEC 6.1, 7.1) with the
passages returned here.
"""

from __future__ import annotations

import re

from rag.retriever import MIN_RELATIVE_SCORE, query_tokens, search

HIERARCHY_QUERY = "Gallup employee engagement hierarchy"
OUTLINE_QUERY = "State of the Team Conversation Outline purpose steps goal results actions review"
RRF_K = 60
CONVERSATION_NAME = re.compile(r"\bstate of the team(?: conversation)?\b|\b(?:the )?team conversation\b", re.IGNORECASE)
CONVERSATION_DOCS = ("d03", "d04")
LEVEL_WORDS = {"basic": r"basic needs?", "individual": r"individual (?:contribution|level|needs?)",
               "teamwork": r"teamwork", "growth": r"growth (?:level|needs?)|the growth"}


def is_hierarchy_question(question: str) -> bool:
    text = question.lower()
    return "engagement" in text and ("hierarchy" in text or "levels" in text)


def is_conversation_question(question: str) -> bool:
    """How to open, run or prepare the team conversation (not what a single item means)."""
    text = question.lower()
    return bool(re.search(r"\b(?:conversation|meeting|discussion)\b", text)) and bool(
        re.search(r"\b(?:open|start|begin|kick off|run|lead|prepare|plan|structure|steps?|agenda|outline|first)\b", text))


def named_level(question: str) -> str | None:
    """The one level a question names, or None."""
    found = [lvl for lvl, pattern in LEVEL_WORDS.items() if re.search(rf"\b(?:{pattern})\b", question, re.IGNORECASE)]
    return found[0] if len(found) == 1 else None


def named_item(question: str) -> str | None:
    """The one Q12 item a question names ("Q07", "q7"), or None for none or several."""
    found = {f"Q{int(n):02d}" for n in re.findall(r"\bq0?([1-9]|1[0-2])\b", question, re.IGNORECASE)}
    return found.pop() if len(found) == 1 else None


def _within_conversation_docs(question: str, k: int) -> list[dict] | None:
    """The question without the conversation's name, searched in d03 and d04 (None: it does not name the
    conversation, or nothing else is left to search for)."""
    rest = CONVERSATION_NAME.sub(" ", question)
    if rest == question or not query_tokens(rest):
        return None
    # BM25 alone: every passage of these two handouts is about the conversation, so embeddings measure the same topic
    # for all of them; the question's own words ("open" ~ "approach", "start") tell them apart
    found = sorted((p for d in CONVERSATION_DOCS for p in search(rest, doc=d, k=k, semantic=False)),
                   key=lambda p: p["score"], reverse=True)
    if not found:  # nothing in the two handouts matches the other words: search everything instead (Q10)
        return None
    return [p for p in found if p["score"] >= MIN_RELATIVE_SCORE * found[0]["score"]][:k]


def _searches(question: str, item_id, level, doc) -> list[tuple[str, dict]]:
    """(query, extra filters) for the second search, if the question needs one."""
    if item_id or level or doc:  # the caller already narrowed it
        return []
    if is_hierarchy_question(question):
        return [(HIERARCHY_QUERY, {"include_overview": True})]
    lvl = named_level(question)
    if lvl:
        return [(question, {"level": lvl})]
    if is_conversation_question(question):
        return [(OUTLINE_QUERY, {})]
    return []


def retrieve_evidence(question: str, k: int = 5, item_id: str | None = None, level: str | None = None,
                      doc: str | None = None) -> list[dict]:
    """Passages for a chat question, at most k, with the same filters as `search()`."""
    if not question or not question.strip() or k <= 0:
        return []
    item_id = item_id or named_item(question)
    narrowed = item_id or level or doc
    within = None if narrowed else _within_conversation_docs(question, max(10, k))
    extra = _searches(question, item_id, level, doc)
    if not extra:
        return within[:k] if within is not None else search(question, item_id=item_id, level=level, doc=doc, k=k)

    scores: dict[str, float] = {}
    passages: dict[str, dict] = {}
    first = {"include_overview": True} if is_hierarchy_question(question) else {}
    lists = [within if within is not None else search(question, k=max(10, k), item_id=item_id, level=level, doc=doc,
                                                      **first)]
    lists += [search(query, k=max(10, k), **{"item_id": item_id, "level": level, "doc": doc, **filters})
              for query, filters in extra]
    for found in lists:
        for rank, passage in enumerate(found, start=1):
            passages[passage["chunk_id"]] = passage
            scores[passage["chunk_id"]] = scores.get(passage["chunk_id"], 0.0) + 1.0 / (RRF_K + rank)
    # the hierarchy page is the answer to a question about the levels: it comes first whenever it was found
    ranked = sorted(scores, key=lambda cid: (passages[cid].get("kind") == "overview", scores[cid]), reverse=True)
    return [passages[cid] for cid in ranked[:k]]
