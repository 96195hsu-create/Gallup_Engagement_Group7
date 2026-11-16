"""Build rag/chunks.jsonl from the four Gallup PDFs in rag/sources/ (SPEC 11). Run from backend/:
`uv run python rag/ingest.py`. The PDFs and chunks.jsonl are git-ignored.

How a page becomes chunks (rebuilt 2026-11-15 after the RAG evaluation, M-10):
1. Lines. Layout noise is dropped: copyright and trademark lines, document codes, the copy notice, page numbers and
   empty bullets. PDF letter-spacing artifacts are repaired ("T eam" -> "Team", "Q¹²" and "Q 12" -> "Q12").
2. Sections. A section starts at a line the document's layout marks as a heading (`SECTION_STARTS`): an item header,
   a numbered step or sign, a titled heading. A heading with no text under it (a running page title, a group heading)
   becomes the parent heading of the sections after it on that page. A document with no layout entry is one section
   per page.
3. Chunks. Each section is one chunk, so one item's guidance is never cut in two and never shares a chunk with another
   item. A section over 200 words is split at sentence or bullet boundaries (`split_into_chunks`).
4. Tags. An item section is tagged with its item only. Other text is tagged with an item only where it names one
   ("Q07."), not where "Q12" names the survey ("Q12 survey", "Q12 employee engagement", "Q12 item", "Q12®"). A range
   ("Q01-Q06") tags its levels only. A passage that lists OVERVIEW_ITEMS or more items (the hierarchy page) gets every
   level and no item, so it never takes an item's place in the cards or the kit.
"""

import json
import re
from datetime import date
from pathlib import Path

from pypdf import PdfReader


# Project paths
RAG_DIR = Path(__file__).resolve().parent
SOURCE_DIR = RAG_DIR / "sources"
OUTPUT_FILE = RAG_DIR / "chunks.jsonl"

# Raised whenever the way chunks are built changes: ensure_index() rebuilds an index made by an older version.
INGEST_VERSION = 2

# Gallup documents approved in the project specification
DOCUMENTS = {
    "d01": "01_Gallup_Employee_Engagement_Hierarchy.pdf",
    "d02": "02_Interpreting_Your_Engagement_Results.pdf",
    "d03": "03_State_of_the_Team_Conversation_Outline.pdf",
    "d04": "04_Five_Signs_of_an_Effective_Team_Conversation.pdf",
}


# Gallup Q12 levels (SPEC 2.1), defined once in the retriever.
try:
    from rag.retriever import ITEM_LEVEL, LEVEL_NAMES
except ImportError:  # run as a script: `python rag/ingest.py`
    from retriever import ITEM_LEVEL, LEVEL_NAMES

LEVEL_ITEMS: dict[str, set[str]] = {}
for _item, _level in ITEM_LEVEL.items():
    LEVEL_ITEMS.setdefault(_level, set()).add(_item)

ITEM = r"Q(?:0[1-9]|1[0-2])"
OVERVIEW_ITEMS = 6      # a passage naming this many items is a list of items, not guidance on one
MIN_BODY_WORDS = 5      # fewer words under a heading: the heading is a title, not a section

# The lines that start a section, per document (matched after repair, at the start of the line). Tabs are kept for
# this match: in d04 a sign number is "1<tab>", a page number is a bare "1".
SECTION_STARTS: dict[str, tuple[str, ...]] = {
    "d01": (r"Gallup.s Employee Engagement Hierarchy$", r"The Elements of Engagement$", rf"{ITEM}$"),
    "d02": (r"Interpreting Your Engagement Results$", r"GrandMean$", r"Strengths and Opportunities$",
            r"Additional Considerations$", r"Key Points to Remember", r"Questions to Ask My Team$"),
    "d03": (r"State of the Team(?: Conversation Outline)?$", r"[1-4] [A-Z]", r"Item-Specific Questions",
            rf"{ITEM}\. "),
    "d04": (r"Five Signs of an Effective State of the", r"[1-5]\t"),
}

# Pages whose sections are steps of one procedure: whole sections are packed together up to 200 words, so the outline
# reaches the kit in two passages (SPEC 7.3 asks for 2 agenda passages from d03) and a step is never cut.
PACKED_PAGES = {("d03", 1)}

NOISE_LINES = (
    r"Copyright\s*©",
    r"[A-Z]{2,4}_[A-Za-z0-9_-]+$",          # document codes such as EED_GCP_..., XC_Res_...
    r"This document may be copied",
    r"\d{1,2}$",                             # page numbers
    r"[•✓–-]\s*$",                           # an empty bullet (the blank lines of a worksheet)
)

# "Q12" naming the survey or the item set, not item 12
SURVEY_USE = r"(?:\s*[®™]|\s+(?:survey|employee|engagement|items?|results|reports?|database)\b)"
RANGE = re.compile(rf"\b({ITEM})\s*[-–]\s*({ITEM})\b", re.IGNORECASE)


def repair(line: str) -> str:
    """PDF extraction artifacts in one line: letter-spaced words, the superscript ¹² and no-break spaces."""
    line = line.replace("\xa0", " ").replace("Q¹²", "Q12")
    line = re.sub(r"\bQ (?=12\b)", "Q", line)
    return re.sub(r"(?<![\w’'])T (?=[a-z]{2,})", "T", line)  # "T eam", "T alk", "T ake"


def clean_text(text: str) -> str:
    """Remove known PDF artifacts while preserving Gallup guidance."""

    lines = text.splitlines()

    cleaned_lines = [
        repair(line).strip()
        for line in lines
        if line.strip()
        and not re.search(
            r"^(EED_GCP_|EED_Col_|XC_Res_|Copyright\s*©)",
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
    """The Q12 items a passage names. A range ("Q01-Q06") and the survey's name ("Q12 survey", "Q12®") are not
    item references."""
    text = RANGE.sub(" ", text)
    return sorted({m.group(0).upper() for m in re.finditer(rf"\b{ITEM}\b(?!{SURVEY_USE})", text, re.IGNORECASE)})


def range_items(text: str) -> list[str]:
    """Every item inside a range such as "Q01-Q06"."""
    items = []
    for start, end in RANGE.findall(text):
        a, b = sorted((int(start[1:]), int(end[1:])))
        items += [f"Q{n:02d}" for n in range(a, b + 1)]
    return items


def extract_levels(item_ids: list[str]) -> list[str]:
    """Return Q12 levels related to the detected items."""
    return [
        level
        for level, items in LEVEL_ITEMS.items()
        if items.intersection(item_ids)
    ]


def kind(item_ids: list[str], levels: list[str], section_item: str | None) -> str:
    """"item": one item's own section; "overview": the list of all items by level; "section": everything else."""
    if section_item:
        return "item"
    return "overview" if not item_ids and len(levels) == len(LEVEL_NAMES) else "section"


def tags(text: str, section_item: str | None = None) -> tuple[list[str], list[str]]:
    """(item_ids, levels) of one chunk. An item section is about its item only; an overview names many items and
    is about all levels."""
    if section_item:
        return [section_item], extract_levels([section_item])
    items = extract_item_ids(text)
    if len(items) >= OVERVIEW_ITEMS:
        return [], list(LEVEL_NAMES)
    return items, extract_levels(items + range_items(text))


def _units(text: str) -> list[str]:
    """Sentences and bullets: the places a long section may be split."""
    return [u for u in re.split(r"(?<=[.?!])\s+(?=[A-Z“\"•✓])|\s+(?=[•✓])", text.strip()) if u.strip()]


def split_into_chunks(
    text: str,
    min_words: int = 80,
    max_words: int = 200,
) -> list[str]:
    """Split text into chunks of at most max_words, at paragraph, sentence or bullet boundaries.

    A single sentence longer than max_words is cut at max_words. A short last chunk joins the one before it when
    the two fit in max_words.
    """
    if not 0 < min_words <= max_words:
        raise ValueError("Invalid chunk size limits")

    units: list[list[str]] = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = clean_text(paragraph)
        for unit in _units(paragraph) if paragraph else []:
            words = unit.split()
            while len(words) > max_words:  # one very long sentence
                units.append(words[:max_words])
                words = words[max_words:]
            if words:
                units.append(words)

    chunks: list[list[str]] = []
    current: list[str] = []
    for words in units:
        if current and len(current) + len(words) > max_words:
            chunks.append(current)
            current = []
        current = current + words
    if current:
        chunks.append(current)

    # Merge short chunks when possible.
    merged: list[list[str]] = []
    for words in chunks:
        if merged and len(words) < min_words and len(merged[-1]) + len(words) <= max_words:
            merged[-1] = merged[-1] + words
        else:
            merged.append(words)
    return [" ".join(words) for words in merged]


def _is_noise(line: str) -> bool:
    return any(re.match(p, line) for p in NOISE_LINES)


def _continues_heading(head: list[str], line: str) -> bool:
    """A heading's second line: "Team Conversation" after "Five Signs of an Effective State of the", or the sign's
    title after its number."""
    last = head[-1]
    if re.fullmatch(r"\d", last):
        return True
    if re.fullmatch(ITEM, last):  # "Q09": the next line is the item's own text
        return False
    return (not re.search(r"[.?!:,;]$", last) and len(line.split()) <= 5 and not re.search(r"[.?!:,;]$", line)
            and not line.isupper() and not line.startswith(("•", "✓")))


def page_sections(doc: str, page_text: str) -> list[dict]:
    """The sections of one page: {"heading", "parent", "text", "item"} (see the module docstring)."""
    starts = [re.compile(p) for p in SECTION_STARTS.get(doc, ())]
    raw_sections: list[dict] = []
    for raw in page_text.splitlines():
        line = repair(raw).strip(" ")
        if not line.strip():
            continue
        if any(s.match(line) for s in starts):
            raw_sections.append({"head": [line.strip()], "body": []})
            continue
        line = line.strip()
        if _is_noise(line):
            continue
        if not raw_sections:
            raw_sections.append({"head": [], "body": []})
        current = raw_sections[-1]
        if current["head"] and not current["body"] and _continues_heading(current["head"], line):
            current["head"].append(line)
        else:
            current["body"].append(line)

    sections, parent = [], ""
    for s in raw_sections:
        heading = clean_text(" ".join(s["head"]))
        body = clean_text("\n".join(s["body"]))
        if len(re.findall(r"[A-Za-z]{2,}", body)) < MIN_BODY_WORDS:
            parent = heading or parent  # a title: it names the sections after it
            continue
        item = re.match(rf"({ITEM})\b", heading)
        sections.append({"heading": heading, "parent": parent, "text": f"{heading} {body}".strip(),
                         "item": item.group(1).upper() if item else None})
    return sections


def _packed(sections: list[dict], max_words: int = 200) -> list[dict]:
    """Consecutive whole sections joined while they fit in max_words; the first section's heading names the chunk."""
    out: list[dict] = []
    for s in sections:
        last = out[-1] if out else None
        if last and len(last["text"].split()) + len(s["text"].split()) <= max_words:
            last["text"] += " " + s["text"]
            last["parts"].append(s["heading"])
        else:
            out.append({**s, "parts": [s["heading"]]})
    for s in out:
        s["heading"] = " · ".join(dict.fromkeys(s["parts"]))
    for s in out[1:]:  # the later steps belong to the procedure the page's first section names
        s["parent"] = s["parent"] or sections[0]["heading"]
    return out


def page_chunks(doc: str, page_text: str, page: int = 0) -> list[dict]:
    """Chunks of one page, in reading order: {"section_heading", "text", "item_ids", "levels"}."""
    sections = page_sections(doc, page_text)
    if (doc, page) in PACKED_PAGES:
        sections = _packed(sections)
    out = []
    for s in sections:
        heading = " · ".join(h for h in (s["parent"], s["heading"]) if h)
        for text in split_into_chunks(s["text"]):
            item_ids, levels = tags(text, s["item"])
            out.append({"section_heading": heading, "text": text, "item_ids": item_ids, "levels": levels,
                        "kind": kind(item_ids, levels, s["item"])})
    return out


def index_version(path: Path | None = None) -> int | None:
    """The INGEST_VERSION an index was built with (None: missing, empty or older than version 2)."""
    path = path or OUTPUT_FILE
    try:
        with path.open(encoding="utf-8") as file:
            first = file.readline()
        return json.loads(first).get("ingest_version") if first.strip() else None
    except (OSError, ValueError):
        return None


def ensure_index() -> bool:
    """Build the index when it is missing or was built by an older ingest, and all four PDFs are there (ENV-03: the
    index is git-ignored, so a teammate who copied the PDFs but never ran this file had no Gallup passages). Returns
    whether an index exists afterwards. A broken PDF leaves things as they were."""
    have_pdfs = all((SOURCE_DIR / name).is_file() for name in DOCUMENTS.values())
    if OUTPUT_FILE.is_file() and (index_version() == INGEST_VERSION or not have_pdfs):
        return True
    if not have_pdfs:
        return False
    try:
        ingest()
    except Exception as e:  # never stop the app over the index; search then uses what was there
        print(f"Could not build the Gallup passage index: {type(e).__name__}")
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

            for chunk_number, chunk in enumerate(page_chunks(doc_id, page_text, page_number), start=1):
                all_chunks.append({
                    "chunk_id": f"{doc_id}-p{page_number}-{chunk_number}",
                    "doc": doc_id,
                    "title": filename.removesuffix(".pdf").replace("_", " "),
                    "publisher": "Gallup",
                    "page_or_section": page_number,
                    "section_heading": chunk["section_heading"],
                    "item_ids": chunk["item_ids"],
                    "levels": chunk["levels"],
                    "kind": chunk["kind"],
                    "source_url": None,
                    "retrieved_on": date.today().isoformat(),
                    "ingest_version": INGEST_VERSION,
                    "text": chunk["text"],
                })
                document_count += 1

        print(f"{doc_id}: {document_count} chunks")

    # Written to a temporary file first, so a failure never leaves half an index.
    tmp = OUTPUT_FILE.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as file:
        for chunk in all_chunks:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    tmp.replace(OUTPUT_FILE)

    print(f"\nTotal chunks: {len(all_chunks)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    ingest()
