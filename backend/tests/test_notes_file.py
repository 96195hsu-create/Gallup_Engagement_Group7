"""Task 03 A4: meeting notes from an uploaded .txt or .pdf (.docx waits for python-docx). Nothing is saved."""

import base64
import io
import sqlite3
import zipfile

from fastapi.testclient import TestClient

from api.main import app
from core.messages import msg
from core.notes_file import MAX_BYTES, extract_text

client = TestClient(app)

NOTES = "On Q02 the team said the request form takes three days."


def _docx(*paragraphs: str) -> bytes:
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
           f'wordprocessingml/2006/main"><w:body>{body}</w:body></w:document>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


def _pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET".encode()
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
            b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 600 144]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
            b"<</Length %d>>stream\n" % len(stream) + stream + b"\nendstream",
            b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj" % i + o + b"endobj\n"
    xref = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % x for x in offsets)
    return out + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % xref


def test_txt_and_pdf_give_text():
    assert extract_text("notes.txt", NOTES.encode()) == (NOTES, None)
    text, error = extract_text("Notes.PDF", _pdf(NOTES))
    assert error is None and NOTES in text


def test_docx_waits_for_python_docx():
    assert extract_text("Notes.DOCX", _docx("First line.", NOTES)) == (None, "UPLOAD_DOCX_PENDING")
    assert msg("UPLOAD_DOCX_PENDING") == "Word files can't be read yet. Please paste the notes instead."


def test_other_types_large_and_damaged_files_are_refused():
    assert MAX_BYTES == 2 * 1024 * 1024
    assert extract_text("notes.rtf", b"x") == (None, "UPLOAD_UNSUPPORTED")
    assert extract_text("notes.txt", b"a" * (MAX_BYTES + 1)) == (None, "UPLOAD_UNSUPPORTED")
    assert extract_text("notes.pdf", b"not a pdf") == (None, "UPLOAD_UNSUPPORTED")
    assert extract_text("notes.txt", b"   \n  ") == (None, "UPLOAD_UNSUPPORTED")


def test_endpoint_returns_text_and_saves_nothing(app_db):
    con = sqlite3.connect(app_db)
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    before = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    body = {"filename": "notes.txt", "data_base64": base64.b64encode(NOTES.encode()).decode()}
    assert client.post("/api/teams/T006/notes/extract", json=body).json() == {"text": NOTES, "message": None}
    bad = client.post("/api/teams/T006/notes/extract", json={"filename": "notes.exe", "data_base64": "eA=="}).json()
    assert bad == {"text": None, "message": msg("UPLOAD_UNSUPPORTED")}
    after = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    assert after == before
