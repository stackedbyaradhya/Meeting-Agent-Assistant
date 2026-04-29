from __future__ import annotations

from io import BytesIO


def parse_transcript_file(file_name: str, content: bytes, content_type: str | None = None) -> str:
    lowered = file_name.lower()
    if lowered.endswith(".pdf") or content_type == "application/pdf":
        return _extract_pdf_text(content)
    if lowered.endswith(".docx") or content_type in {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }:
        return _extract_docx_text(content)
    return content.decode("utf-8", errors="ignore")


def _extract_pdf_text(content: bytes) -> str:
    from PyPDF2 import PdfReader

    reader = PdfReader(BytesIO(content))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _extract_docx_text(content: bytes) -> str:
    from docx import Document

    document = Document(BytesIO(content))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)
