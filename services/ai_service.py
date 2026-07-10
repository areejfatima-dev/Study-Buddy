"""
services/ai_service.py
----------------------
Google Gemini API integration for Study Buddy.
Handles note summarization and MCQ quiz generation.
"""

from __future__ import annotations

import json
import logging
import os
import re
import textwrap
from typing import List

import google.generativeai as genai
from dotenv import load_dotenv
from fastapi import HTTPException

load_dotenv()

logger = logging.getLogger(__name__)


def _get_api_key() -> str:
    return os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY", "")


_API_KEY = _get_api_key()
if _API_KEY:
    genai.configure(api_key=_API_KEY)

# Use gemini-2.0-flash for fast, cost-effective responses
_MODEL_NAME = "gemini-2.0-flash"


def _get_model():
    if not _API_KEY:
        raise RuntimeError("AI service not configured. Please set GEMINI_API_KEY in your .env file.")
    return genai.GenerativeModel(_MODEL_NAME)


def _fallback_summary(notes: str, language: str = "english") -> str:
    cleaned = re.sub(r"\s+", " ", notes or "").strip()
    if not cleaned:
        return "• No notes were provided." if language == "english" else "• کوئی نوٹ فراہم نہیں کیے گئے۔"

    sentences = [item.strip(" -•") for item in re.split(r"(?<=[.!?])\s+|\n+", cleaned) if item.strip()]
    if not sentences:
        sentences = [cleaned]

    bullets = []
    for sentence in sentences[:6]:
        sentence = re.sub(r"\s+", " ", sentence).strip()
        if sentence:
            bullets.append(f"• {sentence}")

    if len(bullets) == 1 and len(cleaned.split()) > 20:
        parts = [part.strip(" -•") for part in re.split(r"[.;:]\s+", cleaned) if part.strip()]
        bullets = [f"• {part}" for part in parts[:5]]

    return "\n".join(bullets)


def _fallback_quiz(notes: str, difficulty: str = "medium", language: str = "english", num_questions: int = 7) -> List[dict]:
    cleaned = re.sub(r"\s+", " ", notes or "").strip()
    if not cleaned:
        cleaned = "Study notes"

    chunks = [chunk.strip(" -•") for chunk in re.split(r"[.;:]\s+", cleaned) if chunk.strip()]
    if not chunks:
        chunks = [cleaned]

    questions = []
    for index, chunk in enumerate(chunks[:max(1, min(num_questions, 5))]):
        questions.append(
            {
                "question": f"What is the main point of this note?" if index == 0 else f"What is the key idea in this note?",
                "options": [
                    {"label": "A", "text": chunk[:80]},
                    {"label": "B", "text": "A supporting example from the notes"},
                    {"label": "C", "text": "A broader concept related to the topic"},
                    {"label": "D", "text": "An unrelated detail"},
                ],
                "correct_answer": "A",
                "explanation": "This answer reflects the main point expressed in the provided notes.",
            }
        )

    return questions


# ──────────────────────────────────────────────────────────────────────────────
# Summarization
# ──────────────────────────────────────────────────────────────────────────────

_SUMMARY_PROMPT = textwrap.dedent(
    """
    You are an expert academic assistant helping students study more effectively.

    Task: Summarize the following notes into a clear, well-organized bullet-point summary.

    Requirements:
    - Use bullet points (start each point with "•")
    - Group related points under bold sub-headings where appropriate (use **Heading**)
    - Keep each bullet concise but informative
    - Preserve all key facts, definitions, formulas, and concepts
    - Output language: {language}
    - If the notes are in a different language, still output in {language}
    - Do NOT add information that isn't in the notes
    - Do NOT include a preamble like "Here is the summary:" — start directly with the content

    Notes:
    ---
    {notes}
    ---
    """
).strip()


def generate_summary(notes: str, language: str = "english") -> str:
    """
    Generate a bullet-point summary of student notes using Gemini.

    Args:
        notes: Raw notes text (English or Urdu)
        language: Output language — "english" or "urdu"

    Returns:
        Formatted summary string
    """
    lang_label = "English" if language == "english" else "Urdu (اردو)"
    prompt = _SUMMARY_PROMPT.format(notes=notes, language=lang_label)

    try:
        model = _get_model()
        response = model.generate_content(prompt)
        generated = getattr(response, "text", "").strip()
        if generated:
            return generated
    except Exception as exc:
        logger.warning("Gemini summarization failed, using fallback summary: %s", exc)

    return _fallback_summary(notes, language)


# ──────────────────────────────────────────────────────────────────────────────
# Highlights Generation
# ──────────────────────────────────────────────────────────────────────────────

_HIGHLIGHT_PROMPT = textwrap.dedent(
    """
    You are an expert academic assistant helping students study.
    
    Task: Read the student notes below and highlight the most important points directly within the text using HTML `<mark>` tags.
    
    Rules:
    - Return the original notes text structure, but wrap the most important terms, key concepts, formulas, definitions, and main takeaways in `<mark>` tags.
    - Example: The formula for force is <mark>F = ma</mark>.
    - Do NOT wrap huge paragraphs; only wrap the critical, high-impact phrases and keywords.
    - Preserve the original language ({language}).
    - Output language: Keep it matching the notes' language.
    - Do NOT include any preamble, introduction, markdown code blocks, or markdown fences. Start directly with the highlighted text.
    
    Notes:
    ---
    {notes}
    ---
    """
).strip()


def _fallback_highlights(notes: str) -> str:
    if not notes or not notes.strip():
        return "<mark>No notes were provided.</mark>"

    lines = notes.split("\n")
    highlighted_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            highlighted_lines.append("")
            continue

        lowered = stripped.lower()
        if any(w in lowered for w in ["important", "define", "definition", "formula", "key", "main", "note"]):
            highlighted_lines.append(f"<mark>{stripped}</mark>")
            continue

        words = re.split(r"(\s+)", stripped)
        if len(words) >= 2:
            candidates = [word for word in words if word and not word.isspace()]
            if candidates:
                target = candidates[0]
                if len(target) > 2:
                    highlighted_lines.append(stripped.replace(target, f"<mark>{target}</mark>", 1))
                    continue

        highlighted_lines.append(f"<mark>{stripped}</mark>")
    return "\n".join(highlighted_lines)


def generate_highlights(notes: str, language: str = "english") -> str:
    """
    Generate the original notes text with key phrases wrapped in HTML <mark> tags using Gemini.
    """
    lang_label = "English" if language == "english" else "Urdu (اردو)"
    prompt = _HIGHLIGHT_PROMPT.format(notes=notes, language=lang_label)

    try:
        model = _get_model()
        response = model.generate_content(prompt)
        generated = getattr(response, "text", "").strip()
        if generated:
            return generated
    except Exception as exc:
        logger.warning("Gemini highlights generation failed, using fallback: %s", exc)

    return _fallback_highlights(notes)


# ──────────────────────────────────────────────────────────────────────────────

# Quiz Generation
# ──────────────────────────────────────────────────────────────────────────────

_DIFFICULTY_INSTRUCTIONS = {
    "easy": (
        "Easy difficulty — direct recall and definition questions. "
        "Students should be able to answer from memory after reading the notes once. "
        "Example: 'What is the definition of X?' or 'Which of the following is Y?'"
    ),
    "medium": (
        "Medium difficulty — questions requiring understanding and light reasoning. "
        "Students must understand the concept, not just recall it. "
        "Example: 'Why does X happen?' or 'What would be the result of Y?'"
    ),
    "hard": (
        "Hard difficulty — questions requiring analysis, comparison, or application to new scenarios. "
        "Students must think critically and apply concepts they've learned. "
        "Example: 'How would X change if Y were different?' or 'Compare X and Z in terms of...'"
    ),
}

_QUIZ_PROMPT = textwrap.dedent(
    """
    You are an expert academic quiz creator helping students prepare for exams.

    Task: Generate exactly {num_questions} multiple-choice questions (MCQs) from the notes below.

    Difficulty: {difficulty_instruction}

    Language: Generate ALL questions, options, and explanations in {language}.

    Rules:
    - Each question must have exactly 4 options labeled A, B, C, D
    - Exactly one option must be correct
    - Options must be plausible (avoid obviously wrong distractors)
    - Include a short explanation (1–2 sentences) for why the correct answer is right
    - Questions must be based ONLY on the provided notes — no outside knowledge
    - Vary the style of questions (don't repeat the same structure)

    Output Format: Return ONLY a valid JSON array with NO markdown fences, NO preamble, NO extra text.
    Each element must have this exact structure:
    {{
        "question": "...",
        "options": [
            {{"label": "A", "text": "..."}},
            {{"label": "B", "text": "..."}},
            {{"label": "C", "text": "..."}},
            {{"label": "D", "text": "..."}}
        ],
        "correct_answer": "A",
        "explanation": "..."
    }}

    Notes:
    ---
    {notes}
    ---
    """
).strip()


def generate_quiz(
    notes: str,
    difficulty: str = "medium",
    language: str = "english",
    num_questions: int = 7,
) -> List[dict]:
    """
    Generate MCQ quiz questions from student notes using Gemini.

    Args:
        notes: Raw notes text
        difficulty: "easy" | "medium" | "hard"
        language: Output language — "english" | "urdu"
        num_questions: Number of MCQs to generate (3–15)

    Returns:
        List of MCQ dicts matching the MCQQuestion schema
    """
    lang_label = "English" if language == "english" else "Urdu (اردو)"
    difficulty_instruction = _DIFFICULTY_INSTRUCTIONS.get(difficulty, _DIFFICULTY_INSTRUCTIONS["medium"])

    prompt = _QUIZ_PROMPT.format(
        num_questions=num_questions,
        difficulty_instruction=difficulty_instruction,
        language=lang_label,
        notes=notes,
    )

    try:
        model = _get_model()
        response = model.generate_content(prompt)
        raw = getattr(response, "text", "").strip()
        if not raw:
            raise ValueError("Gemini returned no quiz content")
    except Exception as exc:
        logger.warning("Gemini quiz generation failed, using fallback quiz: %s", exc)
        return _fallback_quiz(notes, difficulty=difficulty, language=language, num_questions=num_questions)

    # Strip markdown code fences if the model added them anyway
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    raw = raw.strip()

    try:
        questions = json.loads(raw)
    except json.JSONDecodeError as exc:
        # Attempt to extract JSON array from response
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if match:
            try:
                questions = json.loads(match.group())
            except json.JSONDecodeError:
                raise HTTPException(
                    status_code=502,
                    detail="AI returned malformed quiz JSON. Please try again.",
                ) from exc
        else:
            raise HTTPException(
                status_code=502,
                detail="AI returned malformed quiz JSON. Please try again.",
            ) from exc

    if not isinstance(questions, list) or len(questions) == 0:
        raise HTTPException(
            status_code=502,
            detail="AI returned an empty quiz. Please provide more detailed notes.",
        )

    return questions
