"""Resume text extraction: PDF (pypdf) and DOCX (python-docx) -> plain text.

The LLM consumes the parsed text, not the file. A parse yielding very little text
(< ~200 chars) usually means a scanned/image PDF — surfaced to the user in Phase 8.
"""
from __future__ import annotations

import os

SUPPORTED_EXTENSIONS = (".pdf", ".docx")


class UnsupportedResumeType(ValueError):
    pass


def _parse_pdf(path: str) -> str:
    from pypdf import PdfReader

    reader = PdfReader(path)
    parts = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(parts)


def _parse_docx(path: str) -> str:
    import docx

    document = docx.Document(path)
    parts = [p.text for p in document.paragraphs]
    # Include table cell text (skills grids etc.).
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text:
                    parts.append(cell.text)
    return "\n".join(parts)


def parse_resume(path: str, original_filename: str | None = None) -> str:
    name = (original_filename or path).lower()
    ext = os.path.splitext(name)[1]
    if ext == ".pdf":
        text = _parse_pdf(path)
    elif ext == ".docx":
        text = _parse_docx(path)
    else:
        raise UnsupportedResumeType(
            f"Unsupported resume type '{ext}'. Upload a PDF or DOCX."
        )
    # Collapse excessive blank lines / trailing whitespace.
    lines = [ln.rstrip() for ln in text.splitlines()]
    cleaned = "\n".join(lines).strip()
    return cleaned
