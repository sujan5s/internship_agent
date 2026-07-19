"""Resume parser tests: a real PDF fixture and a generated DOCX."""
from __future__ import annotations

import os

import pytest

from app.agent.resume_parser import UnsupportedResumeType, parse_resume

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")
SAMPLE_PDF = os.path.join(FIXTURES, "sample_resume.pdf")


def test_parse_pdf_fixture():
    text = parse_resume(SAMPLE_PDF, "sample_resume.pdf")
    assert "Asha Rao" in text
    assert "FastAPI" in text
    assert "PES University" in text
    assert len(text) > 80


def test_parse_docx(tmp_path):
    import docx

    path = tmp_path / "resume.docx"
    document = docx.Document()
    document.add_heading("Ravi Kumar", level=1)
    document.add_paragraph("Skills: Python, Django, Playwright")
    document.save(path)

    text = parse_resume(str(path), "resume.docx")
    assert "Ravi Kumar" in text
    assert "Django" in text


def test_unsupported_type_raises(tmp_path):
    path = tmp_path / "resume.txt"
    path.write_text("plain text resume")
    with pytest.raises(UnsupportedResumeType):
        parse_resume(str(path), "resume.txt")
