"""PDF text extraction service using PyMuPDF (fitz) with pdfplumber fallback."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Tuple

logger = logging.getLogger("tenderlens.pdf")


def extract_pdf_pages(file_path: Path) -> List[Tuple[int, str]]:
    """Return list of (1-based page_number, page_text) tuples from a PDF file."""
    pages: List[Tuple[int, str]] = []

    try:
        import fitz  # PyMuPDF

        with fitz.open(str(file_path)) as doc:
            for idx, page in enumerate(doc, start=1):
                text = page.get_text("text") or ""
                pages.append((idx, text.strip()))
        if any(txt for _, txt in pages):
            return pages
    except Exception as exc:
        logger.warning("PyMuPDF extraction issue for %s: %s; trying pdfplumber.", file_path.name, exc)

    try:
        import pdfplumber

        pages = []
        with pdfplumber.open(str(file_path)) as pdf:
            for idx, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                pages.append((idx, text.strip()))
        return pages
    except Exception as exc:
        logger.error("Failed to extract PDF %s: %s", file_path.name, exc)
        raise ValueError(f"Unable to extract text from PDF '{file_path.name}': {exc}") from exc
