"""
routers/quiz.py
---------------
Quiz endpoints: generate MCQs, download PDF, and history.
All endpoints require a valid JWT (via get_current_user dependency).
"""

from __future__ import annotations

import json
import os
from typing import List

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import get_db
from fastapi import HTTPException, status
from models.schemas import (
    MCQQuestion,
    QuizGenerateRequest,
    QuizGenerateResponse,
    QuizHistoryItem,
)
from routers.auth import get_current_user
from services import ai_service, db_service, pdf_service

router = APIRouter(prefix="/quiz", tags=["Quiz"])


# ──────────────────────────────────────────────────────────────────────────────
# Generate Quiz
# ──────────────────────────────────────────────────────────────────────────────


@router.post("/generate", response_model=QuizGenerateResponse)
def generate_quiz(
    body: QuizGenerateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Generate MCQ quiz questions from notes using AI.
    Saves the quiz to the database and returns questions with correct answers.
    """
    # If a note_id is supplied, verify it belongs to this user
    if body.note_id is not None:
        note = db_service.get_note_by_id(db, body.note_id, current_user.id)
        if note is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Note not found or does not belong to you.",
            )

    raw_questions = ai_service.generate_quiz(
        notes=body.notes,
        difficulty=body.difficulty,
        language=body.language,
        num_questions=body.num_questions,
    )

    quiz = db_service.create_quiz(
        db,
        user_id=current_user.id,
        difficulty=body.difficulty,
        questions=raw_questions,
        language=body.language,
        note_id=body.note_id,
    )

    # Parse and validate questions
    questions = [MCQQuestion(**q) for q in raw_questions]

    return QuizGenerateResponse(
        quiz_id=quiz.id,
        difficulty=quiz.difficulty,
        language=quiz.language,
        questions=questions,
        created_at=quiz.created_at,
    )


# ──────────────────────────────────────────────────────────────────────────────
# History  (must be BEFORE /{quiz_id} to avoid route shadowing)
# ──────────────────────────────────────────────────────────────────────────────


@router.get("/history", response_model=List[QuizHistoryItem])
def get_quiz_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Return a paginated list of the current user's past quizzes (newest first)."""
    quizzes = db_service.get_quizzes_by_user(db, current_user.id, skip=skip, limit=limit)

    result = []
    for q in quizzes:
        try:
            questions = json.loads(q.questions_json)
            count = len(questions)
        except (json.JSONDecodeError, TypeError):
            count = 0
        result.append(
            QuizHistoryItem(
                id=q.id,
                note_id=q.note_id,
                difficulty=q.difficulty,
                language=q.language,
                question_count=count,
                created_at=q.created_at,
            )
        )
    return result


# ──────────────────────────────────────────────────────────────────────────────
# Download PDF
# ──────────────────────────────────────────────────────────────────────────────


@router.get("/{quiz_id}/download")
def download_quiz_pdf(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Generate and download a PDF of the requested quiz.
    Only the quiz owner can download it.
    """
    quiz = db_service.get_quiz_by_id(db, quiz_id, current_user.id)
    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found or does not belong to you.",
        )

    pdf_path = pdf_service.generate_quiz_pdf(
        questions_json=quiz.questions_json,
        difficulty=quiz.difficulty,
        language=quiz.language,
        quiz_id=quiz.id,
    )

    return FileResponse(
        path=pdf_path,
        filename=f"study_buddy_quiz_{quiz_id}.pdf",
        media_type="application/pdf",
        background=None,
    )
