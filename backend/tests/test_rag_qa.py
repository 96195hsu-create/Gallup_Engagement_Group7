
"""Offline tests for chat evidence retrieval (rag.qa_service.retrieve_evidence)."""

import json
import re

import pytest

import rag.retriever as retriever
from rag.qa_service import retrieve_evidence


@pytest.fixture
def sample_index(tmp_path, monkeypatch):
    """Create a temporary document collection for QA tests."""

    documents = [
        (
            "d01-p1-1",
            "d01",
            "Gallup employee engagement hierarchy includes "
            "basic needs individual teamwork and growth.",
        ),
        (
            "d03-p1-1",
            "d03",
            "Managers discuss engagement survey results "
            "and plan team conversations.",
        ),
        (
            "d04-p1-1",
            "d04",
            "Managers encourage employee participation "
            "in team discussions.",
        ),
        (
            "d04-p2-1",
            "d04",
            "Create an action plan with team members "
            "and assign responsibilities.",
        ),
    ]

    # Add unrelated chunks for stable BM25 scoring.
    for i in range(12):
        documents.append(
            (
                f"d02-p3-{i + 1}",
                "d02",
                f"Reference section{i} example{i} topic{i}.",
            )
        )

    index_path = tmp_path / "chunks.jsonl"

    with index_path.open("w", encoding="utf-8") as file:
        for chunk_id, doc, text in documents:
            chunk = {
                "chunk_id": chunk_id,
                "doc": doc,
                "title": "Synthetic test document",
                "publisher": "Test fixture",
                "page_or_section": 1,
                "section_heading": "Test section",
                "item_ids": [],
                "levels": [],
                "source_url": "",
                "retrieved_on": "",
                "text": text,
            }
            file.write(json.dumps(chunk) + "\n")

    monkeypatch.setattr(
        retriever,
        "CHUNKS_FILE",
        index_path,
    )


def test_hierarchy_question_retrieves_hierarchy_evidence(sample_index):
    results = retrieve_evidence(
        "What are the four levels of employee engagement?",
        k=5,
    )

    ids = [passage["chunk_id"] for passage in results]

    assert len(results) <= 5
    assert "d01-p1-1" in ids


def test_other_questions_keep_normal_retrieval(sample_index):
    question = "How should managers create an action plan after a Gallup survey?"

    expected = retriever.search(question, k=5)
    actual = retrieve_evidence(question, k=5)

    assert [p["chunk_id"] for p in actual] == [
        p["chunk_id"] for p in expected
    ]
def test_retrieve_evidence_passes_filters(monkeypatch):
    """R5: Pass item, level and document filters to retrieval."""
    from rag import qa_service

    captured = {}

    def fake_search(query, **kwargs):
        captured.update(kwargs)
        return []

    monkeypatch.setattr(qa_service, "search", fake_search)

    results = qa_service.retrieve_evidence(
        "How can a manager support Q07?",
        item_id="Q07",
        level="teamwork",
        doc="d01",
        k=3,
    )

    assert results == []
    assert captured == {
        "item_id": "Q07",
        "level": "teamwork",
        "doc": "d01",
        "k": 3,
    }


def test_no_model_call_in_rag():
    """Gallup answers come from the Orchestrator chat: rag/ never asks a model to write text. The one API it uses is
    embeddings (SPEC 11 hybrid scoring), and only in rag/embeddings.py."""
    from pathlib import Path

    rag_dir = Path(__file__).resolve().parents[1] / "rag"
    for path in rag_dir.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "llm.client" not in text, path.name
        assert "responses.create" not in text and "chat.completions" not in text and "completions.create" not in text
        if path.name != "embeddings.py":
            assert "openai" not in text.lower(), path.name
    calls = re.findall(r"self\._client\.([\w.]+)\(", (rag_dir / "embeddings.py").read_text(encoding="utf-8"))
    assert calls == ["embeddings.create"]

