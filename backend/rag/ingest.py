
"""Build rag/chunks.jsonl from the four Gallup PDFs in rag/sources/ (SPEC 11). Run from backend/:
`uv run python rag/ingest.py`. The PDFs and chunks.jsonl are git-ignored."""

import json
import re
from datetime import date
from pathlib import Path

from pypdf import PdfReader


# Project paths
RAG_DIR = Path(__file__).resolve().parent
SOURCE_DIR = RAG_DIR / "sources"
OUTPUT_FILE = RAG_DIR / "chunks.jsonl"


# Gallup documents approved in the project specification
DOCUMENTS = {
    "d01": "01_Gallup_Employee_Engagement_Hierarchy.pdf",
    "d02": "02_Interpreting_Your_Engagement_Results.pdf",
    "d03": "03_State_of_the_Team_Conversation_Outline.pdf",
    "d04": "04_Five_Signs_of_an_Effective_Team_Conversation.pdf",
}


# Gallup Q12 levels (SPEC 2.1), defined once in the retriever.
try:
    from rag.retriever import ITEM_LEVEL
except ImportError:  # run as a script: `python rag/ingest.py`
    from retriever import ITEM_LEVEL

LEVEL_ITEMS: dict[str, set[str]] = {}
for _item, _level in ITEM_LEVEL.items():
    LEVEL_ITEMS.setdefault(_level, set()).add(_item)



def clean_text(text: str) -> str:
    """Remove known PDF artifacts while preserving Gallup guidance."""

    lines = text.splitlines()

    cleaned_lines = [
        line.strip()
        for line in lines
        if line.strip()
        and not re.search(
            r"^(EED_GCP_|EED_Col_|Copyright\s*©)",
            line.strip(),
            flags=re.IGNORECASE,
        )
    ]

    cleaned = re.sub(
        r"\s+",
        " ",
        " ".join(cleaned_lines),
    ).strip()

    # Remove the known Gallup copyright notice,
    # including a partial notice at the end of a page.
    copyright_notice = (
        r"This document may be copied or"
        r"(?: reproduced for individual use\."
        r" It cannot be altered or modified"
        r" without the written permission of Gallup\.)?"
    )

    cleaned = re.sub(
        copyright_notice,
        "",
        cleaned,
        flags=re.IGNORECASE,
    )

    return re.sub(r"\s+", " ", cleaned).strip()



def extract_item_ids(text: str) -> list[str]:
    """Find Q12 item identifiers mentioned in a passage."""
    matches = re.findall(
        r"\bQ(?:0[1-9]|1[0-2])\b",
        text,
        flags=re.IGNORECASE,
    )
    return sorted({item.upper() for item in matches})


def extract_levels(item_ids: list[str]) -> list[str]:
    """Return Q12 levels related to the detected items."""
    return [
        level
        for level, items in LEVEL_ITEMS.items()
        if items.intersection(item_ids)
    ]


def split_into_chunks(
    text: str,
    min_words: int = 80,
    max_words: int = 200,
) -> list[str]:
    """Split PDF text into paragraph-aware chunks.

    Chunks never exceed max_words.
    Short final chunks may remain to preserve source page numbers.
    """
    if not 0 < min_words <= max_words:
        raise ValueError("Invalid chunk size limits")

    paragraphs = [
        clean_text(paragraph)
        for paragraph in re.split(r"\n\s*\n", text)
        if clean_text(paragraph)
    ]

    chunks = []
    current = []

    for paragraph in paragraphs:
        words = paragraph.split()

        while words:
            remaining = max_words - len(current)

            if not remaining:
                chunks.append(" ".join(current))
                current = []
                remaining = max_words

            # Keep a paragraph together when it fits into a new chunk.
            if current and len(words) > remaining:
                if len(current) >= min_words:
                    chunks.append(" ".join(current))
                    current = []
                    continue

            current.extend(words[:remaining])
            words = words[remaining:]

            if len(current) == max_words:
                chunks.append(" ".join(current))
                current = []


    if current:
        chunks.append(" ".join(current))

    # Merge short chunks when possible, without crossing pages.
    merged = []

    for chunk in chunks:
        word_count = len(chunk.split())

        if (
            merged
            and word_count < min_words
            and len(merged[-1].split()) + word_count <= max_words
        ):
            merged[-1] = merged[-1] + " " + chunk
        else:
            merged.append(chunk)

    return merged



def ensure_index() -> bool:
    """Build the index when it is missing and all four PDFs are there (ENV-03): the index is git-ignored, so a teammate
    who copied the PDFs but never ran this file had no Gallup passages, hence no Gallup guidance or questions in the
    kit. Returns whether an index exists afterwards. A broken PDF leaves things as they were."""
    if OUTPUT_FILE.is_file():
        return True
    if not all((SOURCE_DIR / name).is_file() for name in DOCUMENTS.values()):
        return False
    try:
        ingest()
    except Exception as e:  # never stop the app over the index; search then returns nothing, as before
        print(f"Could not build the Gallup passage index: {type(e).__name__}")
        return False
    return OUTPUT_FILE.is_file()


def ingest() -> None:
    """Extract and index the four Gallup PDF documents."""
    all_chunks = []

    for doc_id, filename in DOCUMENTS.items():
        pdf_path = SOURCE_DIR / filename

        if not pdf_path.is_file():
            raise FileNotFoundError(
                f"Missing Gallup source: {pdf_path}"
            )

        reader = PdfReader(str(pdf_path))
        document_count = 0

        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""

            if not page_text.strip():
                continue

            page_chunks = split_into_chunks(page_text)

            for chunk_number, chunk_text in enumerate(
                page_chunks,
                start=1,
            ):
                item_ids = extract_item_ids(chunk_text)

                chunk = {
                    "chunk_id": (
                        f"{doc_id}-p{page_number}-{chunk_number}"
                    ),
                    "doc": doc_id,
                    "title": filename.removesuffix(".pdf").replace(
                        "_", " "
                    ),
                    "publisher": "Gallup",
                    "page_or_section": page_number,
                    "section_heading": "",
                    "item_ids": item_ids,
                    "levels": extract_levels(item_ids),
                    "source_url": None,
                    "retrieved_on": date.today().isoformat(),
                    "text": chunk_text,
                }

                all_chunks.append(chunk)
                document_count += 1

        print(f"{doc_id}: {document_count} chunks")

    # Save all retrieved passages locally.
    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for chunk in all_chunks:
            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    print(f"\nTotal chunks: {len(all_chunks)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    ingest()
