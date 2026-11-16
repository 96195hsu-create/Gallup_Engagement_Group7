
"""Offline tests for Gallup BM25 retrieval."""

import json

import pytest

import rag.retriever as retriever


@pytest.fixture
def sample_chunks(tmp_path, monkeypatch):
    """Create a temporary retrieval index without Gallup PDFs."""

    data = [
        (
            "d01-p1-1",
            "d01",
            "Gallup engagement hierarchy basic needs individual teamwork growth",
            ["Q01", "Q07", "Q12"],
            ["basic", "teamwork", "growth"],
        ),
        (
            "d01-p2-1",
            "d01",
            "Employee opinions count and teamwork participation Q07",
            ["Q07"],
            ["teamwork"],
        ),
        (
            "d01-p2-2",
            "d01",
            "Individual development recognition and employee progress",
            ["Q03", "Q11"],
            ["individual", "growth"],
        ),
        (
            "d02-p1-1",
            "d02",
            "Interpret survey scores strengths and opportunities",
            ["Q02"],
            ["basic"],
        ),
        (
            "d03-p1-1",
            "d03",
            "Team conversation discussion questions and planning",
            [],
            ["teamwork"],
        ),
        (
            "d04-p1-1",
            "d04",
            "Managers encourage participation in team conversations",
            [],
            ["teamwork"],
        ),
        (
            "d04-p2-1",
            "d04",
            "Action plan commitments responsibilities and follow through",
            [],
            [],
        ),
    ]

    # Additional unrelated documents make BM25 scoring meaningful.
    for i in range(8):
        data.append(
            (
                f"d02-p3-{i + 1}",
                "d02",
                f"Reference material section{i} topic{i} example{i}",
                [],
                [],
            )
        )

    chunks = []

    for chunk_id, doc, content, item_ids, levels in data:
        chunks.append(
            {
                "chunk_id": chunk_id,
                "doc": doc,
                "title": "Synthetic test document",
                "publisher": "Test fixture",
                "page_or_section": 1,
                "section_heading": "Test section",
                "item_ids": item_ids,
                "levels": levels,
                "source_url": "",
                "retrieved_on": "",
                "text": content,
            }
        )

    index_path = tmp_path / "chunks.jsonl"

    with index_path.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(chunk) + "\n")

    monkeypatch.setattr(
        retriever,
        "CHUNKS_FILE",
        index_path,
    )

    return chunks


def test_index_loads(sample_chunks):
    chunks = retriever.load_chunks()

    assert len(chunks) == len(sample_chunks)


def test_chunks_have_valid_metadata(sample_chunks):
    chunks = retriever.load_chunks()

    assert chunks

    for chunk in chunks:
        assert chunk["chunk_id"]
        assert chunk["doc"]
        assert chunk["text"].strip()
        assert chunk["page_or_section"] >= 1
        assert len(chunk["text"].split()) <= 200


def test_search_returns_results(sample_chunks):
    results = retriever.search(
        "engagement hierarchy growth",
        k=3,
    )

    assert results
    assert len(results) <= 3
    assert all(result["score"] > 0 for result in results)


def test_filter_by_document(sample_chunks):
    results = retriever.search(
        "conversation questions",
        doc="d03",
    )

    assert results
    assert all(
        result["doc"] == "d03"
        for result in results
    )


def test_filter_by_q12_item(sample_chunks):
    results = retriever.search(
        "employee opinions count Q07",
        item_id="Q07",
    )

    assert results
    assert "Q07" in results[0]["item_ids"]
    assert len({r["chunk_id"] for r in results}) == len(results)


def test_filter_by_level(sample_chunks):
    results = retriever.search(
        "teamwork participation",
        level="teamwork",
    )

    assert results
    assert all(
        "teamwork" in result["levels"]
        for result in results
    )


def test_empty_query_returns_no_results(sample_chunks):
    assert retriever.search("") == []


def test_unknown_document_returns_no_results(sample_chunks):
    assert retriever.search(
        "engagement",
        doc="unknown_document",
    ) == []


def test_q07_full_corpus_scoring(sample_chunks):
    """Q07 scores should be calculated on the full corpus."""

    results = retriever.search(
        "employee opinions count Q07",
        item_id="Q07",
        k=5,
    )

    assert results
    assert "Q07" in results[0]["item_ids"]
    assert all(result["score"] > 0 for result in results)


def test_missing_index_returns_empty(tmp_path, monkeypatch):
    """Retrieval must work safely when the index is absent."""

    missing_path = tmp_path / "missing.jsonl"

    monkeypatch.setattr(
        retriever,
        "CHUNKS_FILE",
        missing_path,
    )

    assert retriever.load_chunks() == []
    assert retriever.search("Gallup engagement") == []

def test_ingest_text_processing():
    """Check cleaning, Q12 extraction, and chunk size limits."""
    from rag.ingest import (
        clean_text,
        extract_item_ids,
        extract_levels,
        split_into_chunks,
    )

    sample = (
        "EED_GCP_internal\n"
        "Q07. Employee opinions are considered.\n"
        "Q12. Employees have opportunities to grow."
    )

    cleaned = clean_text(sample)

    assert "EED_GCP_internal" not in cleaned
    assert "Q07" in cleaned
    assert "Q12" in cleaned

    assert extract_item_ids(cleaned) == ["Q07", "Q12"]
    assert extract_levels(["Q07", "Q12"]) == [
    "teamwork",
    "growth",
]

    long_text = " ".join(["engagement"] * 450)
    chunks = split_into_chunks(long_text)

    assert len(chunks) == 3
    assert all(len(chunk.split()) <= 200 for chunk in chunks)
    assert " ".join(chunks).split() == long_text.split()


def test_short_chunks_are_merged():
    """Short trailing chunks should merge when space allows."""
    from rag.ingest import split_into_chunks

    text = " ".join(["engagement"] * 210)

    chunks = split_into_chunks(
        text,
        min_words=80,
        max_words=200,
    )

    assert len(chunks) == 2
    assert len(chunks[0].split()) == 200
    assert len(chunks[1].split()) == 10

    # A short chunk must not be merged if it exceeds the limit.
    assert all(len(chunk.split()) <= 200 for chunk in chunks)

    # No source text should be lost.
    assert " ".join(chunks).split() == text.split()


def test_short_chunk_merges_when_there_is_space():
    """A short final paragraph joins the preceding chunk."""
    from rag.ingest import split_into_chunks

    first = " ".join(["engagement"] * 100)
    second = " ".join(["teamwork"] * 30)

    text = first + "\n\n" + second

    chunks = split_into_chunks(
        text,
        min_words=80,
        max_words=200,
    )

    assert len(chunks) == 1
    assert len(chunks[0].split()) == 130
    assert chunks[0].split() == text.split()

def test_clean_text_removes_copyright_notice():
    """Remove copyright notices without losing useful content."""
    from rag.ingest import clean_text

    text = (
        "Gallup guidance. "
        "This document may be copied or reproduced for individual use. "
        "It cannot be altered or modified without the written permission of Gallup. "
        "State of the Team Conversation Outline"
    )

    result = clean_text(text)

    assert "This document may be copied" not in result
    assert "State of the Team Conversation Outline" in result
    assert result.startswith("Gallup guidance.")

    partial = clean_text(
        "Gallup guidance. This document may be copied or"
    )

    assert partial == "Gallup guidance."


def _write_index(path, rows):
    path.write_text(
        "\n".join(
            json.dumps({"chunk_id": cid, "doc": "d01", "title": "T", "page_or_section": 1,
                        "text": text, "item_ids": items, "levels": levels})
            for cid, text, items, levels in rows
        ),
        encoding="utf-8",
    )


def test_search_falls_back_when_item_has_fewer_than_two_passages(tmp_path, monkeypatch):
    """SPEC 11: fewer than 2 passages for an item -> query + level name, no item filter. No local data needed."""
    index = tmp_path / "chunks.jsonl"
    _write_index(index, [
        ("d01-p1-1", "Q07 employee opinions matter at work.", ["Q07"], ["teamwork"]),
        ("d01-p1-2", "Teamwork means the team belongs together.", [], []),
        ("d01-p1-3", "Team members discuss their opinions.", [], []),
        ("d01-p1-4", "Growth opportunities for employees.", ["Q12"], ["growth"]),
    ] + [(f"d02-p9-{i}", f"filler{i} words{i}", [], []) for i in range(6)])
    monkeypatch.setattr(retriever, "CHUNKS_FILE", index)

    results = retriever.search("Q07 opinions", item_id="Q07", k=3)

    ids = [r["chunk_id"] for r in results]
    assert ids[0] == "d01-p1-1"
    assert len(results) >= 2 and len(set(ids)) == len(ids)
    assert "d01-p1-2" in ids  # found only through the level name "Teamwork"
    assert "d01-p1-4" not in ids


def test_no_fallback_when_the_item_has_enough_passages(sample_chunks):
    results = retriever.search("opinions teamwork", item_id="Q07", k=5)
    if sum("Q07" in r["item_ids"] for r in results) >= 2:
        assert all("Q07" in r["item_ids"] for r in results)


def test_level_names_follow_spec():
    assert retriever.level_name("Q04") == "Individual Contribution"
    assert retriever.level_name("Q00") == "" and retriever.level_name(None) == ""


def test_for_model_keeps_only_the_spec_fields(sample_chunks):
    passages = retriever.for_model(retriever.search("engagement hierarchy growth", k=2))
    assert passages and all(set(p) == set(retriever.MODEL_FIELDS) for p in passages)


def test_index_is_cached_and_rebuilt_when_the_file_changes(tmp_path, monkeypatch):
    import os

    index = tmp_path / "chunks.jsonl"
    _write_index(index, [("d01-p1-1", "alpha engagement", [], []), ("d01-p1-2", "beta", [], [])])
    monkeypatch.setattr(retriever, "CHUNKS_FILE", index)
    calls = []
    real = retriever.BM25Okapi
    monkeypatch.setattr(retriever, "BM25Okapi", lambda docs: calls.append(1) or real(docs))

    retriever.search("alpha")
    retriever.search("alpha engagement")
    assert len(calls) == 1  # built once

    _write_index(index, [("d01-p1-1", "gamma engagement", [], []), ("d01-p1-2", "beta", [], []),
                         ("d01-p1-3", "delta", [], [])])
    stat = index.stat()
    os.utime(index, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))
    assert [r["chunk_id"] for r in retriever.search("gamma")] == ["d01-p1-1"]
    assert len(calls) == 2  # rebuilt after the change



def test_a_missing_index_is_built_from_the_pdfs_or_left_alone(tmp_path, monkeypatch):
    """ENV-03: the index is git-ignored; with the four PDFs it is built on start, without them nothing fails."""
    from rag import ingest

    out = tmp_path / "chunks.jsonl"
    monkeypatch.setattr(ingest, "OUTPUT_FILE", out)
    monkeypatch.setattr(ingest, "SOURCE_DIR", tmp_path / "no-pdfs")
    assert ingest.ensure_index() is False and not out.exists()

    built = []
    monkeypatch.setattr(ingest, "SOURCE_DIR", tmp_path)
    for name in ingest.DOCUMENTS.values():
        (tmp_path / name).write_bytes(b"%PDF-1.4")
    current = json.dumps({"ingest_version": ingest.INGEST_VERSION}) + "\n"
    monkeypatch.setattr(ingest, "ingest", lambda: (built.append(1), out.write_text(current)))
    assert ingest.ensure_index() is True and built == [1]
    assert ingest.ensure_index() is True and built == [1]  # an index of the current version is never rebuilt
