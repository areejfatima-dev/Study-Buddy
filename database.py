"""
database.py
-----------
SQLAlchemy engine, session factory, and ORM models for Study Buddy.
Creates study_buddy.db (SQLite) automatically on first run.
"""

import os
from datetime import datetime

from dotenv import load_dotenv
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./study_buddy.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # needed for SQLite + FastAPI
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


# ──────────────────────────────────────────────────────────────────────────────
# ORM Models
# ──────────────────────────────────────────────────────────────────────────────


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(200), unique=True, index=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    notes = relationship("Note", back_populates="owner", cascade="all, delete-orphan")
    quizzes = relationship("Quiz", back_populates="owner", cascade="all, delete-orphan")


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=True)          # first 80 chars of content
    content = Column(Text, nullable=False)               # original notes text
    summary = Column(Text, nullable=True)                # AI-generated summary
    highlights = Column(Text, nullable=True)             # AI-generated highlights with mark tags
    language = Column(String(20), default="english")     # "english" | "urdu"
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="notes")
    quizzes = relationship("Quiz", back_populates="note", cascade="all, delete-orphan")


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    note_id = Column(Integer, ForeignKey("notes.id"), nullable=True)
    difficulty = Column(String(20), nullable=False)      # "easy" | "medium" | "hard"
    questions_json = Column(Text, nullable=False)         # JSON string of MCQ list
    language = Column(String(20), default="english")
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="quizzes")
    note = relationship("Note", back_populates="quizzes")


# ──────────────────────────────────────────────────────────────────────────────
# Dependency: get_db
# ──────────────────────────────────────────────────────────────────────────────


def get_db():
    """FastAPI dependency that yields a database session and closes it after use."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Create all tables if they don't exist yet. Called once at app startup."""
    Base.metadata.create_all(bind=engine)
    
    # Inspect notes table and add highlights column if not exists
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    columns = [col["name"] for col in inspector.get_columns("notes")]
    if "highlights" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE notes ADD COLUMN highlights TEXT;"))

