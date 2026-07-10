"""
services/db_service.py
----------------------
CRUD helper functions used by routers.
Keeps router files clean — all DB logic lives here.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from database import Note, Quiz, User


# ──────────────────────────────────────────────────────────────────────────────
# User CRUD
# ──────────────────────────────────────────────────────────────────────────────


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email.lower()).first()


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, name: str, email: str, hashed_password: str) -> User:
    user = User(
        name=name,
        email=email.lower(),
        hashed_password=hashed_password,
        created_at=datetime.utcnow(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# ──────────────────────────────────────────────────────────────────────────────
# Note CRUD
# ──────────────────────────────────────────────────────────────────────────────


def create_note(
    db: Session,
    user_id: int,
    content: str,
    summary: Optional[str] = None,
    language: str = "english",
    highlights: Optional[str] = None,
) -> Note:
    title = (content[:80] + "…") if len(content) > 80 else content
    note = Note(
        user_id=user_id,
        title=title,
        content=content,
        summary=summary,
        language=language,
        highlights=highlights,
        created_at=datetime.utcnow(),
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def get_notes_by_user(db: Session, user_id: int, skip: int = 0, limit: int = 50) -> List[Note]:
    return (
        db.query(Note)
        .filter(Note.user_id == user_id)
        .order_by(Note.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_note_by_id(db: Session, note_id: int, user_id: int) -> Optional[Note]:
    return db.query(Note).filter(Note.id == note_id, Note.user_id == user_id).first()


def update_note_highlights(
    db: Session,
    note_id: int,
    user_id: int,
    highlights: str,
) -> Optional[Note]:
    note = get_note_by_id(db, note_id, user_id)
    if note:
        note.highlights = highlights
        db.commit()
        db.refresh(note)
    return note


def update_note_summary(
    db: Session,
    note_id: int,
    user_id: int,
    summary: str,
) -> Optional[Note]:
    note = get_note_by_id(db, note_id, user_id)
    if note:
        note.summary = summary
        db.commit()
        db.refresh(note)
    return note



# ──────────────────────────────────────────────────────────────────────────────
# Quiz CRUD
# ──────────────────────────────────────────────────────────────────────────────


def create_quiz(
    db: Session,
    user_id: int,
    difficulty: str,
    questions: list,
    language: str,
    note_id: Optional[int] = None,
) -> Quiz:
    quiz = Quiz(
        user_id=user_id,
        note_id=note_id,
        difficulty=difficulty,
        questions_json=json.dumps(questions, ensure_ascii=False),
        language=language,
        created_at=datetime.utcnow(),
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    return quiz


def get_quizzes_by_user(db: Session, user_id: int, skip: int = 0, limit: int = 50) -> List[Quiz]:
    return (
        db.query(Quiz)
        .filter(Quiz.user_id == user_id)
        .order_by(Quiz.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_quiz_by_id(db: Session, quiz_id: int, user_id: int) -> Optional[Quiz]:
    return db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == user_id).first()


def delete_note(db: Session, note_id: int, user_id: int) -> bool:
    note = get_note_by_id(db, note_id, user_id)
    if not note:
        return False
    db.delete(note)
    db.commit()
    return True
