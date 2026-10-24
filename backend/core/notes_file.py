"""Meeting notes from an uploaded file (task 03 A4, SPEC v1.7 6.6 Step 5).

Turns a .txt or .pdf file into plain text for the notes box. Nothing is saved here: the manager checks the text, and
only "Organize notes" writes a draft. Notes are not blocked by the input check (SPEC 9.1).
- `.docx` is read only after the team approves `python-docx`; until then -> `UPLOAD_DOCX_PENDING`.
- Other types, files over 2 MB, or files with no readable text -> `UPLOAD_UNSUPPORTED`.
"""

from __future__ import annotations

import io

import config

MAX_BYTES = config.NOTES_UPLOAD_MAX_BYTES


def _pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    return "\n".join((page.extract_text() or "") for page in PdfReader(io.BytesIO(data)).pages)


def extract_text(filename: str, data: bytes) -> tuple[str | None, str | None]:
    """(text, None) on success, or (None, message key) when the file can't be used."""
    name = (filename or "").lower()
    if name.endswith(".docx"):
        return None, "UPLOAD_DOCX_PENDING"
    if not name.endswith((".txt", ".pdf")) or len(data) > MAX_BYTES:
        return None, "UPLOAD_UNSUPPORTED"
    try:
        text = data.decode("utf-8-sig", errors="replace") if name.endswith(".txt") else _pdf_text(data)
    except Exception:  # a damaged or mislabelled file: say so instead of failing
        return None, "UPLOAD_UNSUPPORTED"
    text = "\n".join(line.rstrip() for line in text.replace("\r\n", "\n").split("\n")).strip()
    return (text, None) if text else (None, "UPLOAD_UNSUPPORTED")
