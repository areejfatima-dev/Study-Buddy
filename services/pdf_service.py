"""
services/pdf_service.py
-----------------------
PDF generation for Study Buddy quiz export using fpdf2.
Produces a clean, styled PDF with quiz questions, options, and answer key.
"""

from __future__ import annotations

import json
import os
import tempfile
from typing import List

from fastapi import HTTPException


def safe_latin1(text: str) -> str:
    """
    Ensures that strings contain only characters supported by standard PDF latin-1 fonts.
    Replaces common unicode punctuation with ascii equivalents.
    """
    if not text:
        return ""
    replacements = {
        "\u2013": "-",  # en-dash
        "\u2014": "-",  # em-dash
        "\u2018": "'",  # left single quote
        "\u2019": "'",  # right single quote
        "\u201c": '"',  # left double quote
        "\u201d": '"',  # right double quote
        "\u2022": "*",  # bullet
        "\u2026": "...", # ellipsis
    }
    for orig, rep in replacements.items():
        text = text.replace(orig, rep)
    
    # Encode to latin-1, replacing any remaining unsupported characters with a placeholder
    return text.encode("latin-1", errors="replace").decode("latin-1")


def generate_quiz_pdf(
    questions_json: str,
    difficulty: str,
    language: str,
    quiz_id: int,
) -> str:
    """
    Generate a PDF file from quiz questions JSON and return the temp file path.

    Args:
        questions_json: JSON string of MCQ list (from database)
        difficulty: "easy" | "medium" | "hard"
        language: "english" | "urdu"
        quiz_id: Used in the PDF title

    Returns:
        Absolute path to the generated temporary PDF file

    Raises:
        HTTPException 500 if PDF generation fails
    """
    try:
        from fpdf import FPDF
    except ImportError:
        raise HTTPException(status_code=500, detail="PDF generation library not installed.")

    try:
        questions = json.loads(questions_json)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail="Corrupt quiz data in database.") from exc

    # ─── Set up PDF ───────────────────────────────────────────────────────────
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Colors
    PURPLE = (108, 60, 225)   # #6C3CE1
    DARK   = (30, 20, 60)     # near-black
    GRAY   = (100, 100, 120)

    # ─── Header ───────────────────────────────────────────────────────────────
    pdf.set_fill_color(*PURPLE)
    pdf.rect(0, 0, 210, 30, style="F")

    pdf.set_font("Helvetica", style="B", size=18)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, 8)
    pdf.cell(0, 10, "Study Buddy - Quiz", ln=False)

    pdf.set_font("Helvetica", size=10)
    pdf.set_xy(10, 20)
    pdf.cell(0, 6, f"Quiz #{quiz_id}  |  Difficulty: {difficulty.capitalize()}  |  Language: {language.capitalize()}", ln=True)

    pdf.set_text_color(*DARK)
    pdf.ln(10)

    # ─── Questions ────────────────────────────────────────────────────────────
    for i, q in enumerate(questions, start=1):
        question_text = safe_latin1(q.get("question", ""))
        options = q.get("options", [])
        correct = safe_latin1(q.get("correct_answer", ""))
        explanation = safe_latin1(q.get("explanation", ""))

        # Question number + text
        pdf.set_font("Helvetica", style="B", size=11)
        pdf.set_text_color(*PURPLE)
        pdf.multi_cell(0, 7, f"Q{i}.", ln=True)
        pdf.set_xy(pdf.get_x() + 10, pdf.get_y() - 7)

        pdf.set_font("Helvetica", style="B", size=11)
        pdf.set_text_color(*DARK)
        pdf.set_x(10)
        pdf.multi_cell(0, 7, f"Q{i}. {question_text}")
        pdf.ln(2)

        # Options
        pdf.set_font("Helvetica", size=10)
        for opt in options:
            label = safe_latin1(opt.get("label", ""))
            text = safe_latin1(opt.get("text", ""))
            pdf.set_x(18)
            pdf.set_text_color(*GRAY)
            pdf.multi_cell(0, 6, f"  {label})  {text}")

        pdf.ln(3)

        # Separator line
        pdf.set_draw_color(220, 215, 240)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(4)

    # ─── Answer Key ───────────────────────────────────────────────────────────
    pdf.add_page()

    pdf.set_fill_color(*PURPLE)
    pdf.rect(0, 0, 210, 18, style="F")
    pdf.set_font("Helvetica", style="B", size=14)
    pdf.set_text_color(255, 255, 255)
    pdf.set_xy(10, 4)
    pdf.cell(0, 10, "Answer Key", ln=True)

    pdf.set_text_color(*DARK)
    pdf.ln(8)

    for i, q in enumerate(questions, start=1):
        correct = safe_latin1(q.get("correct_answer", "?"))
        explanation = safe_latin1(q.get("explanation", ""))

        pdf.set_font("Helvetica", style="B", size=10)
        pdf.set_text_color(*PURPLE)
        pdf.set_x(10)
        pdf.cell(20, 6, f"Q{i}:  {correct}", ln=False)

        if explanation:
            pdf.set_font("Helvetica", style="", size=9)
            pdf.set_text_color(*GRAY)
            pdf.multi_cell(0, 6, explanation)
        else:
            pdf.ln()

        pdf.ln(1)

    # ─── Footer ───────────────────────────────────────────────────────────────
    pdf.set_y(-15)
    pdf.set_font("Helvetica", size=8)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 10, "Generated by Study Buddy | studybuddy.app", align="C")

    # ─── Save to temp file ────────────────────────────────────────────────────
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf", prefix=f"quiz_{quiz_id}_")
    tmp.close()

    pdf.output(tmp.name)
    return tmp.name
