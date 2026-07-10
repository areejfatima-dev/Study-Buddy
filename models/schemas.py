"""
models/schemas.py
-----------------
Pydantic v2 request and response schemas for Study Buddy API.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# ──────────────────────────────────────────────────────────────────────────────
# Auth Schemas
# ──────────────────────────────────────────────────────────────────────────────


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────────────────────────────────────
# Notes Schemas
# ──────────────────────────────────────────────────────────────────────────────


class SummarizeRequest(BaseModel):
    notes: str = Field(..., min_length=10, max_length=50_000)
    language: str = Field(default="english", pattern="^(english|urdu)$")
    note_id: Optional[int] = None



class SummarizeResponse(BaseModel):
    note_id: int
    summary: Optional[str] = None
    highlights: Optional[str] = None
    language: str
    created_at: datetime

    model_config = {"from_attributes": True}


class NoteHistoryItem(BaseModel):
    id: int
    title: Optional[str]
    content: Optional[str] = None
    summary: Optional[str] = None
    highlights: Optional[str] = None
    language: str
    created_at: datetime


    model_config = {"from_attributes": True}


class UploadResponse(BaseModel):
    extracted_text: str
    char_count: int


# ──────────────────────────────────────────────────────────────────────────────
# Quiz Schemas
# ──────────────────────────────────────────────────────────────────────────────


class MCQOption(BaseModel):
    label: str          # "A", "B", "C", "D"
    text: str


class MCQQuestion(BaseModel):
    question: str
    options: List[MCQOption]
    correct_answer: str  # "A", "B", "C", or "D"
    explanation: Optional[str] = None


class QuizGenerateRequest(BaseModel):
    notes: str = Field(..., min_length=10, max_length=50_000)
    difficulty: str = Field(..., pattern="^(easy|medium|hard)$")
    language: str = Field(default="english", pattern="^(english|urdu)$")
    num_questions: int = Field(default=7, ge=3, le=15)
    note_id: Optional[int] = None


class QuizGenerateResponse(BaseModel):
    quiz_id: int
    difficulty: str
    language: str
    questions: List[MCQQuestion]
    created_at: datetime

    model_config = {"from_attributes": True}


class QuizHistoryItem(BaseModel):
    id: int
    note_id: Optional[int]
    difficulty: str
    language: str
    question_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────────────────────────────────────
# Generic
# ──────────────────────────────────────────────────────────────────────────────


class MessageResponse(BaseModel):
    message: str


class ErrorResponse(BaseModel):
    detail: str
