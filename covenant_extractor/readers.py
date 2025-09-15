from __future__ import annotations

import os
from typing import List


def _read_text_file_guess_encoding(file_path: str) -> str:
    """Read a text file trying a few common encodings with replacement on errors.

    Tries utf-8, utf-16, and latin-1 in order. Falls back to utf-8 with replacement.
    """
    candidate_encodings: List[str] = ["utf-8", "utf-16", "latin-1"]
    for encoding in candidate_encodings:
        try:
            with open(file_path, "r", encoding=encoding, errors="strict") as handle:
                return handle.read()
        except Exception:
            continue
    with open(file_path, "r", encoding="utf-8", errors="replace") as handle:
        return handle.read()


def _read_pdf_file(file_path: str) -> str:
    """Extract text from a PDF using pypdf."""
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception as import_error:  # pragma: no cover - optional dep
        raise RuntimeError(
            "Missing dependency 'pypdf'. Please install with: pip install pypdf"
        ) from import_error

    reader = PdfReader(file_path)
    extracted_pages: List[str] = []
    if reader.is_encrypted:
        try:
            reader.decrypt("")  # try empty password
        except Exception:
            pass
    for page in reader.pages:
        try:
            page_text = page.extract_text() or ""
        except Exception:
            page_text = ""
        extracted_pages.append(page_text)
    return "\n".join(extracted_pages)


def _read_docx_file(file_path: str) -> str:
    """Extract text from a DOCX using python-docx."""
    try:
        from docx import Document  # type: ignore
    except Exception as import_error:  # pragma: no cover - optional dep
        raise RuntimeError(
            "Missing dependency 'python-docx'. Install with: pip install python-docx"
        ) from import_error

    document = Document(file_path)
    paragraphs: List[str] = [paragraph.text for paragraph in document.paragraphs]
    return "\n".join(paragraphs)


def read_text_from_file(file_path: str) -> str:
    """Read text content from .txt, .pdf, or .docx files.

    Args:
        file_path: Absolute or relative path to the file.

    Returns:
        Extracted plain text.

    Raises:
        ValueError: If the file extension is not supported.
        RuntimeError: If optional dependencies are missing for PDFs or DOCX.
    """
    _, extension = os.path.splitext(file_path.lower())
    if extension == ".txt":
        return _read_text_file_guess_encoding(file_path)
    if extension == ".pdf":
        return _read_pdf_file(file_path)
    if extension == ".docx":
        return _read_docx_file(file_path)
    raise ValueError(f"Unsupported file type: {extension}. Use .txt, .pdf, or .docx.")

