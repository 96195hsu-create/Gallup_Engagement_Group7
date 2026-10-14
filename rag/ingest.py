"""Build rag/chunks.jsonl from the Gallup PDFs in rag/sources/ (SPEC 11). Not built yet (phase P5).

Plan: pypdf per page -> paragraphs of 80-200 words -> chunk_id "<doc>-p<page>-<n>" with doc, title,
publisher, page_or_section, section_heading, item_ids, levels, source_url, retrieved_on.
"""

if __name__ == "__main__":
    raise SystemExit("rag/ingest.py is not built yet (phase P5).")
