"""
services/file_extract_service.py
---------------------------------
Text extraction from PDF and DOCX files uploaded by students.
"""

from __future__ import annotations

import io

from fastapi import HTTPException


def extract_text_from_pdf(content: bytes) -> str:
    """
    Extract plain text from a PDF file's raw bytes using pypdf.

    Raises:
        HTTPException 400 if the PDF has no extractable text (e.g. scanned image PDF)
        HTTPException 400 if the file cannot be read as a PDF
    """
    try:
        from pypdf import PdfReader
    except ImportError:
        raise HTTPException(status_code=500, detail="PDF extraction library not installed.")

    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not read the PDF file. It may be corrupted or password-protected: {str(exc)}",
        ) from exc

    text_parts: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        text_parts.append(page_text)

    full_text = "\n".join(text_parts).strip()

    if not full_text:
        raise HTTPException(
            status_code=422,
            detail=(
                "This PDF appears to contain only images or scanned pages — "
                "no text could be extracted. Please copy and paste your notes "
                "manually into the text area instead."
            ),
        )

    return full_text


def extract_text_from_docx(content: bytes) -> str:
    """
    Extract plain text from a DOCX file's raw bytes using python-docx.

    Raises:
        HTTPException 400 if the file cannot be read as a DOCX
    """
    try:
        from docx import Document
    except ImportError:
        raise HTTPException(status_code=500, detail="DOCX extraction library not installed.")

    try:
        doc = Document(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not read the DOCX file. It may be corrupted: {str(exc)}",
        ) from exc

    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    full_text = "\n".join(paragraphs).strip()

    if not full_text:
        raise HTTPException(
            status_code=422,
            detail=(
                "No text could be extracted from this Word document. "
                "Please paste your notes manually into the text area."
            ),
        )

    return full_text


def extract_text_from_file(filename: str, content: bytes) -> str:
    """
    Dispatch extraction based on file extension.

    Args:
        filename: Original filename (used to detect extension)
        content: Raw file bytes

    Returns:
        Extracted plain text string

    Raises:
        HTTPException 400 for unsupported file types
    """
    lower = filename.lower()

    if lower.endswith(".pdf"):
        return extract_text_from_pdf(content)
    elif lower.endswith(".docx"):
        return extract_text_from_docx(content)
    else:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload a .pdf or .docx file only.",
        )
