"""
routers/notes.py
----------------
Notes endpoints: file upload (PDF/DOCX), AI summarization, and history.
All endpoints require a valid JWT (via get_current_user dependency).
"""

from __future__ import annotations

import os
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from database import get_db
from models.schemas import (
    NoteHistoryItem,
    SummarizeRequest,
    SummarizeResponse,
    UploadResponse,
    MessageResponse,
)
from routers.auth import get_current_user
from services import ai_service, db_service, file_extract_service

router = APIRouter(prefix="/notes", tags=["Notes"])

_MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_SIZE", str(10 * 1024 * 1024)))  # 10 MB default


# ──────────────────────────────────────────────────────────────────────────────
# File Upload
# ──────────────────────────────────────────────────────────────────────────────


@router.post("/upload", response_model=UploadResponse)
async def upload_notes(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
):
    """
    Upload a PDF or DOCX file; extract and return the text.
    The frontend auto-fills the textarea for the student to review before submitting.
    """
    filename = file.filename or ""

    # Validate extension
    lower = filename.lower()
    if not (lower.endswith(".pdf") or lower.endswith(".docx")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Please upload a .pdf or .docx file.",
        )

    # Read and validate size
    content = await file.read()
    if len(content) > _MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum allowed size is {_MAX_UPLOAD_BYTES // (1024*1024)} MB.",
        )

    extracted_text = file_extract_service.extract_text_from_file(filename, content)
    return UploadResponse(extracted_text=extracted_text, char_count=len(extracted_text))


# ──────────────────────────────────────────────────────────────────────────────
# Summarize
# ──────────────────────────────────────────────────────────────────────────────


@router.post("/summarize", response_model=SummarizeResponse)
def summarize_notes(
    body: SummarizeRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Generate an AI bullet-point summary from the provided notes.
    Saves the note + summary to the database and returns both.
    """
    summary = ai_service.generate_summary(body.notes, body.language)
    if body.note_id:
        note = db_service.update_note_summary(db, body.note_id, current_user.id, summary)
        if not note:
            note = db_service.create_note(
                db,
                user_id=current_user.id,
                content=body.notes,
                summary=summary,
                language=body.language,
            )
    else:
        note = db_service.create_note(
            db,
            user_id=current_user.id,
            content=body.notes,
            summary=summary,
            language=body.language,
        )
    return SummarizeResponse(
        note_id=note.id,
        summary=note.summary,
        highlights=note.highlights,
        language=note.language,
        created_at=note.created_at,
    )


@router.post("/highlight", response_model=SummarizeResponse)
def highlight_notes(
    body: SummarizeRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Generate AI highlights (wrapping key terms/formulas in HTML <mark> tags).
    Saves or updates the note in the database and returns it.
    """
    highlights = ai_service.generate_highlights(body.notes, body.language)
    if body.note_id:
        note = db_service.update_note_highlights(db, body.note_id, current_user.id, highlights)
        if not note:
            note = db_service.create_note(
                db,
                user_id=current_user.id,
                content=body.notes,
                highlights=highlights,
                language=body.language,
            )
    else:
        note = db_service.create_note(
            db,
            user_id=current_user.id,
            content=body.notes,
            highlights=highlights,
            language=body.language,
        )
    return SummarizeResponse(
        note_id=note.id,
        summary=note.summary,
        highlights=note.highlights,
        language=note.language,
        created_at=note.created_at,
    )



# ──────────────────────────────────────────────────────────────────────────────
# History
# ──────────────────────────────────────────────────────────────────────────────


@router.get("/history", response_model=List[NoteHistoryItem])
def get_notes_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Return a paginated list of the current user's past notes (newest first)."""
    notes = db_service.get_notes_by_user(db, current_user.id, skip=skip, limit=limit)
    return notes


@router.delete("/{note_id}", response_model=MessageResponse)
def delete_note(
    note_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Delete a note and its associated quizzes (due to cascade)."""
    success = db_service.delete_note(db, note_id, current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found or does not belong to you.",
        )
    return MessageResponse(message="Note deleted successfully.")
