"""RAG rebuilt after the evaluation (M-10 precision@3 0.61, 2026-11-15): chunks follow the handouts' sections, item
tags come from the structure, and retrieval scores content words. The page texts below are invented in the layout of
the four handouts (the PDFs are Gallup content and are not in the repository)."""

import json

import pytest

import rag.retriever as retriever
from rag import ingest
from rag.qa_service import named_item, named_level, retrieve_evidence

ELEMENTS_PAGE = """Copyright © 2023 Example, Inc. All rights reserved.
EED_Col_Example_bk
The Elements of Engagement
Q01
 I know what my work is.
Focus Line: People need a clear aim so that they can put their effort where it matters.
Q09
 My fellow workers
are doing careful work.
Proud Line: People want colleagues who care about careful work and say so openly.
Q12
 I have learned something new.
Stretch Line: Learning new things keeps people curious and brings new ideas to the team."""

QUESTIONS_PAGE = """State of the T eam Conversation Outline
This document may be copied or reproduced for individual use.
Item-Specific Questions to Guide Discussion
Q05. Someone Notices Me
How do you show colleagues that you notice them?
What could we do to check in with each other more often?
Q07. Voices Heard
Which suggestions from the team have we acted on?
When did an idea of yours change how we work?
2"""


def test_item_pages_give_one_chunk_per_item_tagged_with_that_item_only():
    chunks = ingest.page_chunks("d01", ELEMENTS_PAGE)
    assert [c["item_ids"] for c in chunks] == [["Q01"], ["Q09"], ["Q12"]]
    assert [c["levels"] for c in chunks] == [["basic"], ["teamwork"], ["growth"]]
    assert all(c["kind"] == "item" for c in chunks)
    # the item's own text is not taken into its heading ("Q09" then "My fellow workers")
    assert chunks[1]["section_heading"] == "The Elements of Engagement · Q09"
    assert chunks[1]["text"].startswith("Q09 My fellow workers are doing careful work. Proud Line:")
    assert "Copyright" not in json.dumps(chunks) and "EED_" not in json.dumps(chunks)


def test_an_item_section_is_never_cut_or_shared():
    """Finding 2: an item's guidance was cut in two by the 200-word split and its second half lost the item tag."""
    page = "The Elements of Engagement\n" + "\n".join(
        f"Q{n:02d}\n Item statement {n}.\n" + " ".join(["Guidance sentence for this item."] * 8) for n in range(1, 13))
    chunks = ingest.page_chunks("d01", page)
    assert len(chunks) == 12 and all(len(c["item_ids"]) == 1 for c in chunks)
    assert all(c["text"].endswith("Guidance sentence for this item.") for c in chunks)


def test_question_pages_keep_their_group_heading_and_drop_running_headers():
    chunks = ingest.page_chunks("d03", QUESTIONS_PAGE, page=2)
    assert [c["item_ids"] for c in chunks] == [["Q05"], ["Q07"]]
    assert chunks[0]["section_heading"] == "Item-Specific Questions to Guide Discussion · Q05. Someone Notices Me"
    assert chunks[1]["text"].endswith("change how we work?")  # the page number "2" is not text
    assert "copied" not in chunks[0]["text"]


@pytest.mark.parametrize("text", [
    "Our Q12 survey results arrived today.",
    "Example ® and Q12® are marks.",
    "The best Q12 item in our report.",
    "Our Q12 employee engagement numbers went up.",
    "Two Q 12 items were low.",
])
def test_q12_naming_the_survey_is_not_item_12(text):
    """Finding 3: four passages where "Q12" meant the survey were tagged as item 12."""
    assert ingest.extract_item_ids(ingest.repair(text)) == []


def test_a_range_tags_levels_not_items():
    item_ids, levels = ingest.tags("Look first at the early elements (Q01-Q06).")
    assert item_ids == [] and levels == ["basic", "individual"]


def test_a_list_of_all_items_is_an_overview_without_item_tags():
    """Finding 1: the hierarchy page listed all 12 items, was tagged with all 12 and took a slot in every item's
    three passages."""
    text = " ".join(f"Q{n:02d}. Statement {n}." for n in range(12, 0, -1))
    item_ids, levels = ingest.tags(text)
    assert item_ids == [] and levels == list(retriever.LEVEL_NAMES)
    assert ingest.kind(item_ids, levels, None) == "overview"


def test_repairs_letter_spacing_and_superscript():
    assert ingest.repair("Identify a T eam Goal; T alk About Progress") == "Identify a Team Goal; Talk About Progress"
    assert ingest.repair("Analyze Gallup Q¹² Survey Results") == "Analyze Gallup Q12 Survey Results"
    assert ingest.repair("A team member") == "A team member"  # a real one-letter word stays


def test_long_sections_split_at_sentences():
    text = " ".join(f"Sentence number {i} has exactly seven words." for i in range(40))  # 280 words
    chunks = ingest.split_into_chunks(text)
    assert len(chunks) == 2 and all(len(c.split()) <= 200 for c in chunks)
    assert all(c.endswith("words.") for c in chunks)
    assert " ".join(chunks).split() == text.split()


def test_outline_steps_are_packed_whole_with_the_outline_title():
    """SPEC 7.3 takes 2 agenda passages from d03: the whole outline must fit in them, no step cut."""
    steps = "\n".join(f"{n} Step Title {n}\n" + " ".join([f"Step {n} explains one part of the outline."] * 6)
                      for n in range(1, 5))
    page = "State of the Team\nConversation Outline\nThe purpose of this conversation is to listen and plan.\n" + steps
    chunks = ingest.page_chunks("d03", page, page=1)
    assert len(chunks) == 2
    assert chunks[0]["section_heading"].startswith("State of the Team Conversation Outline · 1 Step Title 1")
    assert chunks[1]["section_heading"].startswith("State of the Team Conversation Outline · ")
    assert all(f"{n} Step Title {n}" in " ".join(c["text"] for c in chunks) for n in range(1, 5))
    assert chunks[0]["text"].startswith("State of the Team Conversation Outline The purpose")
    assert chunks[1]["text"].startswith(tuple(f"{n} Step Title {n} " for n in range(2, 5)))  # starts at a step


def test_a_sign_number_starts_a_section_and_a_page_number_does_not():
    page = "1\nFive Signs of an Effective State of the\nTeam Conversation\nIntro text that sets the scene for all.\n" \
           " 1\t\nThe manager is curious.\nThe manager listens to the team first.\n 2\t\nEveryone takes part.\n" \
           "Members speak more than the manager does."
    chunks = ingest.page_chunks("d04", page)
    assert [c["section_heading"] for c in chunks] == [
        "Five Signs of an Effective State of the Team Conversation", "1 The manager is curious.",
        "2 Everyone takes part."]


def test_an_index_from_an_older_ingest_is_rebuilt_when_the_pdfs_are_there(tmp_path, monkeypatch):
    out = tmp_path / "chunks.jsonl"
    out.write_text(json.dumps({"chunk_id": "d01-p1-1", "text": "old"}) + "\n")  # no ingest_version: version 1
    monkeypatch.setattr(ingest, "OUTPUT_FILE", out)
    monkeypatch.setattr(ingest, "SOURCE_DIR", tmp_path / "no-pdfs")
    assert ingest.ensure_index() is True and "old" in out.read_text()  # without the PDFs the old index is kept

    monkeypatch.setattr(ingest, "SOURCE_DIR", tmp_path)
    for name in ingest.DOCUMENTS.values():
        (tmp_path / name).write_bytes(b"%PDF-1.4")
    built = []
    monkeypatch.setattr(ingest, "ingest", lambda: (built.append(1), out.write_text(
        json.dumps({"ingest_version": ingest.INGEST_VERSION}) + "\n")))
    assert ingest.ensure_index() is True and built == [1]


# ---------------------------------------------------------------- retrieval

def test_tokens_keep_content_words_in_one_form():
    assert retriever.tokenize("How can I make sure my team's opinions count?") == ["team", "opinion", "count"]
    for a, b in [("opinions", "opinion"), ("learning", "learn"), ("encourages", "encouraged"),
                 ("opportunities", "opportunity"), ("cares", "care"), ("values", "valued")]:
        assert retriever.stem(a) == retriever.stem(b), (a, b)
    assert retriever.query_tokens("What does Gallup say about pay?") == ["pay", "pay"]  # the topic word only


def _index(tmp_path, monkeypatch, rows):
    path = tmp_path / "chunks.jsonl"
    path.write_text("\n".join(json.dumps({"chunk_id": cid, "doc": doc, "title": "T", "page_or_section": 1,
                                          "section_heading": head, "text": text, "item_ids": items,
                                          "levels": levels, "kind": kind})
                              for cid, doc, head, text, items, levels, kind in rows), encoding="utf-8")
    monkeypatch.setattr(retriever, "CHUNKS_FILE", path)


@pytest.fixture
def layout_index(tmp_path, monkeypatch):
    all_levels = list(retriever.LEVEL_NAMES)
    _index(tmp_path, monkeypatch, [
        ("d01-p1-1", "d01", "Engagement Hierarchy", "GROWTH Q12 learn TEAMWORK Q07 opinions count BASIC NEEDS Q01 "
         "know what is expected", [], all_levels, "overview"),
        ("d01-p2-7", "d01", "Elements · Q07", "Q07 My ideas are heard. Hear me: ideas and opinions count here.",
         ["Q07"], ["teamwork"], "item"),
        ("d03-p2-7", "d03", "Questions · Q07. Opinions Count", "Q07. Which suggestions have we acted on?",
         ["Q07"], ["teamwork"], "item"),
        ("d03-p2-10", "d03", "Questions · Q10. Friends", "Q10. How do we make sure we have more good moments?",
         ["Q10"], ["teamwork"], "item"),
        ("d02-p2-1", "d02", "Key Points", "The early elements (Q01-Q06) are the foundation of the rest; "
         "basic needs come first.", [], ["basic", "individual"], "section"),
        ("d03-p1-1", "d03", "State of the Team Conversation Outline · 1 Identify a Goal",
         "The purpose is to listen. Identify a team performance goal.", [], [], "section"),
        ("d04-p1-1", "d04", "Five Signs", "Five signs of an effective State of the Team conversation.", [], [],
         "section"),
    ] + [(f"d02-p9-{i}", "d02", "", f"filler{i} team topic{i} engagement", [], [], "section") for i in range(10)])


def test_the_overview_only_answers_questions_about_the_levels(layout_index):
    assert "d01-p1-1" not in [p["chunk_id"] for p in retriever.search("opinions count", k=5)]
    assert "d01-p1-1" in [p["chunk_id"] for p in retriever.search("opinions count", k=5, include_overview=True)]
    assert retrieve_evidence("What are the levels of the engagement hierarchy?", k=3)[0]["chunk_id"] == "d01-p1-1"


def test_weak_matches_are_left_out(layout_index):
    """C1: "make sure" matched an unrelated item's questions; filler words no longer count."""
    ids = [p["chunk_id"] for p in retrieve_evidence("How can I make sure my team's opinions count?", k=3)]
    assert set(ids) == {"d01-p2-7", "d03-p2-7"}


def test_a_topic_the_handouts_do_not_cover_finds_nothing(layout_index):
    assert retrieve_evidence("What does Gallup say about salaries?", k=3) == []


def test_the_heading_counts_for_the_ranking(layout_index):
    assert retriever.search("opinions count", item_id="Q07", k=3)[0]["chunk_id"] in {"d01-p2-7", "d03-p2-7"}
    assert [p["chunk_id"] for p in retriever.search("Hear me opinions", item_id="Q07", k=3)][0] == "d01-p2-7"


def test_a_named_item_is_searched_with_its_filter(layout_index):
    assert named_item("What does Gallup say about Q07?") == "Q07" and named_item("q7 or Q10?") is None
    assert {p["chunk_id"] for p in retrieve_evidence("What does Gallup say about Q07?", k=3)} == {"d01-p2-7", "d03-p2-7"}


def test_a_named_level_and_the_conversation_get_their_own_search(layout_index):
    assert named_level("Why are basic needs the foundation?") == "basic" and named_level("How do we grow?") is None
    assert retrieve_evidence("Why are basic needs the foundation of engagement?", k=3)[0]["chunk_id"] == "d02-p2-1"
    ids = [p["chunk_id"] for p in retrieve_evidence("How should I open the State of the Team conversation?", k=3)]
    assert "d03-p1-1" in ids  # the Conversation Outline, found by the second search


def test_a_synonym_lifts_a_passage_but_the_managers_words_count_more():
    tokens = retriever.query_tokens("How do I recognize the team?")
    assert tokens.count(retriever.stem("recognize")) == 2  # the manager's own word, twice
    assert retriever.stem("recognition") in tokens and retriever.stem("praise") in tokens  # synonyms, once
    assert tokens.count(retriever.stem("praise")) == 1


def test_naming_the_conversation_searches_its_handouts_with_the_other_words(tmp_path, monkeypatch):
    """C3 (judge 1/3): every passage of d03 and d04 contains "State of the Team conversation", so the name ranked
    the handout's general passages first; the question's own words ("open" ~ "approaches") now decide."""
    _index(tmp_path, monkeypatch, [
        ("d04-p1-1", "d04", "Five Signs of an Effective State of the Team Conversation",
         "State of the Team conversation benefits. A State of the Team conversation done well helps the team.",
         [], [], "section"),
        ("d04-p1-2", "d04", "1 The manager approaches the conversation with curiosity",
         "The manager approaches the State of the Team conversation with curiosity and listens.", [], [], "section"),
        ("d04-p2-1", "d04", "4 The team owns its plan",
         "In the State of the Team conversation the team owns its action plan.", [], [], "section"),
        ("d01-p2-9", "d01", "Q09", "Open and honest communication about quality work.", ["Q09"], ["teamwork"], "item"),
    ] + [(f"d02-p9-{i}", "d02", "", f"filler{i} team topic{i}", [], [], "section") for i in range(10)])
    ids = [p["chunk_id"] for p in retrieve_evidence("How should I open the State of the Team conversation?", k=3)]
    assert ids[0] == "d04-p1-2"
    assert "d01-p2-9" not in ids  # "open" in another handout is not about the conversation


# ---------------------------------------------------------------- embeddings (SPEC 11 hybrid scoring)

class VectorTable:
    """A test embedder: fixed vectors by keyword, so meaning can be tested without the API. Counts its calls."""

    deployment = "test-embed"

    def __init__(self, table: dict[str, list[float]], fail: bool = False):
        self.table, self.fail, self.calls, self.texts = table, fail, 0, 0

    def embed(self, texts):
        self.calls += 1
        self.texts += len(texts)
        if self.fail:
            return None
        return [next((v for word, v in self.table.items() if word in t.lower()), [0.0, 0.0, 1.0]) for t in texts]


@pytest.fixture
def vector_files(tmp_path, monkeypatch):
    from rag import embeddings

    monkeypatch.setattr(embeddings, "VECTORS_FILE", tmp_path / "vectors.json")
    monkeypatch.setattr(embeddings, "QUERY_CACHE_FILE", tmp_path / "query_vectors.json")
    yield embeddings
    embeddings.set_embedder(None)


@pytest.fixture
def meaning_index(tmp_path, monkeypatch):
    _index(tmp_path, monkeypatch, [
        ("d01-p2-5", "d01", "Q05", "Q05 Someone at work seems to look after me as a person.", ["Q05"], ["individual"],
         "item"),
        ("d01-p2-2", "d01", "Q02", "Q02 The tools I need to do my job.", ["Q02"], ["basic"], "item"),
        ("d03-p1-1", "d03", "Outline", "Collaborate to set the performance goal of the group.", [], [], "section"),
    ] + [(f"d02-p9-{i}", "d02", "", f"filler{i} subject{i}", [], [], "section") for i in range(8)])


def test_meaning_finds_a_passage_that_shares_no_words(meaning_index, vector_files):
    """"How do I show the staff that I am kind?" shares no content word with Q05's text; the vectors say they mean the
    same thing, and the hybrid score finds it."""
    vector_files.set_embedder(VectorTable({"kind": [1.0, 0.0, 0.0], "look after": [0.95, 0.1, 0.0],
                                           "tools": [0.0, 1.0, 0.0]}))
    question = "How do I show the staff that I am kind?"
    retriever_ids = [p["chunk_id"] for p in retriever.search(question, k=3)]
    assert retriever_ids == ["d01-p2-5"]
    vector_files.set_embedder(None)
    assert retriever.search(question, k=3) == []  # BM25 alone has nothing to match


def test_a_question_the_handouts_do_not_cover_finds_nothing_with_vectors(meaning_index, vector_files):
    vector_files.set_embedder(VectorTable({"look after": [1.0, 0.0, 0.0], "tools": [0.0, 1.0, 0.0],
                                           "france": [0.0, 0.0, -1.0]}))
    assert retriever.search("What is the capital of France?", k=3) == []


def test_an_item_keeps_both_its_sections_whatever_the_vectors_say(tmp_path, monkeypatch, vector_files):
    _index(tmp_path, monkeypatch, [
        ("d01-p2-4", "d01", "Q04", "Q04 Praise for good work.", ["Q04"], ["individual"], "item"),
        ("d03-p2-4", "d03", "Q04. Recognition", "Q04. Who helps you see your value?", ["Q04"], ["individual"], "item"),
        ("d01-p2-11", "d01", "Q11", "Q11 Someone talked about my progress.", ["Q11"], ["growth"], "item"),
    ] + [(f"d02-p9-{i}", "d02", "", f"filler{i}", [], [], "section") for i in range(8)])
    vector_files.set_embedder(VectorTable({"praise for good": [1.0, 0.0, 0.0], "recognition or praise": [1.0, 0.0, 0.0]}))
    ids = [p["chunk_id"] for p in retriever.search("I received recognition or praise.", item_id="Q04", k=3)]
    assert sorted(ids) == ["d01-p2-4", "d03-p2-4"]  # the second one scores far lower, and is still kept; no fallback


def test_vectors_are_made_once_and_only_for_changed_passages(meaning_index, vector_files, tmp_path, monkeypatch):
    table = VectorTable({"kind": [1.0, 0.0, 0.0], "look after": [0.95, 0.1, 0.0]})
    vector_files.set_embedder(table)
    retriever.search("How am I kind?", k=3)
    retriever.search("How am I kind?", k=3)
    assert table.calls == 2  # the passages once, the query once (then from the cache)
    assert table.texts == 11 + 1

    vector_files.set_embedder(table)  # a new start: vectors and query come from the files
    retriever.search("How am I kind?", k=3)
    assert table.calls == 2

    stored = json.loads((tmp_path / "chunks.jsonl").read_text().splitlines()[1])
    stored["text"] = "Q02 Changed text about tools."
    lines = (tmp_path / "chunks.jsonl").read_text().splitlines()
    lines[1] = json.dumps(stored)
    (tmp_path / "chunks.jsonl").write_text("\n".join(lines))
    retriever.search("How am I kind?", k=3)
    assert table.calls == 3 and table.texts == 13  # only the changed passage
    saved = json.loads((tmp_path / "vectors.json").read_text())
    assert "How am I kind?" not in (tmp_path / "query_vectors.json").read_text()  # the question is not stored
    assert saved["deployment"] == "test-embed" and len(saved["items"]) == 11


def test_a_failed_embedding_call_falls_back_to_bm25(meaning_index, vector_files):
    vector_files.set_embedder(VectorTable({}, fail=True))
    assert [p["chunk_id"] for p in retriever.search("tools for my job", k=3)] == ["d01-p2-2"]


def test_embedding_calls_are_logged_without_text(app_db):
    from core.db import connect
    from rag import embeddings

    embeddings._log("text-embedding-3-small", 3, 42, 120, None)
    with connect() as con:
        row = con.execute("SELECT * FROM agent_calls WHERE agent='rag' ORDER BY call_id DESC LIMIT 1").fetchone()
    assert (row["mode"], row["tokens_in"], row["input_json"]) == ("embed", 42, '{"texts": 3}')


def test_inside_the_conversation_handouts_words_decide_not_vectors(tmp_path, monkeypatch, vector_files):
    """Round 3 of the judge: with vectors, C3 got "everyone takes part" for "how should I open" (every passage of
    d03/d04 has the same topic, so similarity cannot tell them apart); the question's own words decide there."""
    _index(tmp_path, monkeypatch, [
        ("d04-p1-2", "d04", "1 The manager approaches the conversation with curiosity",
         "The manager approaches the State of the Team conversation with curiosity.", [], [], "section"),
        ("d04-p1-3", "d04", "2 Everyone takes part", "Every member of the team takes part in the State of the Team "
         "conversation.", [], [], "section"),
    ] + [(f"d02-p9-{i}", "d02", "", f"filler{i} team topic{i}", [], [], "section") for i in range(10)])
    vector_files.set_embedder(VectorTable({"open": [1.0, 0.0, 0.0], "every member": [1.0, 0.0, 0.0],
                                           "approaches": [0.0, 1.0, 0.0]}))
    ids = [p["chunk_id"] for p in retrieve_evidence("How should I open the State of the Team conversation?", k=3)]
    assert ids[0] == "d04-p1-2"


def test_ing_forms_with_a_doubled_letter_match_their_verb():
    """Found with the real model, 2026-11-16 (chat Q10): "running" became "runn" and missed the "run / lead" synonyms."""
    for a, b in [("running", "run"), ("planned", "plan"), ("getting", "get")]:
        assert retriever.stem(a) == retriever.stem(b)


def test_naming_the_conversation_falls_back_to_all_handouts_when_its_handouts_have_nothing(tmp_path, monkeypatch):
    """Q10: "What does Gallup say about running the team conversation?" found nothing in d03/d04 with its other
    words and returned no passage at all; it now searches every handout instead."""
    from rag.qa_service import _within_conversation_docs

    _index(tmp_path, monkeypatch, [
        ("d04-p1-1", "d04", "Five Signs", "A State of the Team conversation done well.", [], [], "section"),
        ("d01-p2-9", "d01", "Q09", "Quality work matters.", ["Q09"], ["teamwork"], "item"),
    ] + [(f"d02-p9-{i}", "d02", "", f"filler{i}", [], [], "section") for i in range(8)])
    assert _within_conversation_docs("How do I juggle the team conversation?", 3) is None
