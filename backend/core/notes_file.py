"""Meeting notes from an uploaded file (task 03 A4, SPEC 5.2 "Organize notes": typed, pasted or uploaded).

Turns a .txt, .docx or .pdf file into plain text for the notes box. Nothing is saved here: the manager checks the
text, and only "Confirm meeting record" writes a record. The input guard runs later, at "Organize notes", like for
typed notes. .docx is read with the standard library (a .docx file is a zip of XML), so no new dependency is needed.
"""

from __future__ import annotations

import io
import zipfile
from xml.etree import ElementTree

MAX_BYTES = 2 * 1024 * 1024  # task 03 A4: 2 MB
KINDS = (".txt", ".docx", ".pdf")
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = ElementTree.fromstring(z.read("word/document.xml"))
    paragraphs = []
    for p in root.iter(f"{_W}p"):
        parts = []
        for node in p.iter():
            if node.tag == f"{_W}t" and node.text:
                parts.append(node.text)
            elif node.tag == f"{_W}tab":
                parts.append("\t")
            elif node.tag in (f"{_W}br", f"{_W}cr"):
                parts.append("\n")
        paragraphs.append("".join(parts))
    return "\n".join(paragraphs)


def _pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    return "\n".join((page.extract_text() or "") for page in PdfReader(io.BytesIO(data)).pages)


def extract_text(filename: str, data: bytes) -> tuple[str | None, str | None]:
    """(text, None) on success, or (None, message key) when the file can't be used."""
    name = (filename or "").lower()
    kind = next((k for k in KINDS if name.endswith(k)), None)
    if kind is None:
        return None, "UPLOAD_TYPE"
    if len(data) > MAX_BYTES:
        return None, "UPLOAD_TOO_LARGE"
    try:
        if kind == ".txt":
            text = data.decode("utf-8-sig", errors="replace")
        elif kind == ".docx":
            text = _docx_text(data)
        else:
            text = _pdf_text(data)
    except Exception:  # a damaged or mislabelled file: say so instead of failing
        return None, "UPLOAD_UNREADABLE"
    text = "\n".join(line.rstrip() for line in text.replace("\r\n", "\n").split("\n")).strip()
    return (text, None) if text else (None, "UPLOAD_UNREADABLE")
