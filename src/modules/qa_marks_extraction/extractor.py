"""Extract question-answer pairs and marks from OCR page text.

Parses OCR output to produce structured question records. Does NOT evaluate
answers or assign awarded marks.
"""

import json
import re

from src.common.config import load_config

# Patterns for detecting question numbers
_Q_NUM_RE = re.compile(
    r"(?:^|\n)\s*(?:Q|q|Question)\s*(\d+[a-z]?)[\.\)\:]",
    re.MULTILINE,
)

# Patterns for extracting marks from text
_MARKS_PATTERNS = [
    re.compile(r"\[(\d+)\s*[Mm]arks?\]"),         # [3 Marks] or [1 Mark]
    re.compile(r"\((\d+)\s*[Mm]arks?\)"),          # (3 Marks)
    re.compile(r"(\d+)\s*[Mm]\b"),                 # 3M or 3m
    re.compile(r"[Mm]arks?\s*[:\-]\s*(\d+)"),      # Marks: 5
    re.compile(r"\[(\d+)\]"),                      # [2]
    re.compile(r"\((\d+)\)"),                      # (2)
    re.compile(r"(\d+)\s*[×x]\s*\d+\s*=\s*\d+"),  # 1 × 5 = 5 (uses first number)
]

# Keywords for detecting question type
_TYPE_KEYWORDS = {
    "fill_blank": [
        r"fill\s+in\s+the\s+blank",
        r"____+",
        r"\.{3,}",
    ],
    "true_false": [
        r"true\s+or\s+false",
        r"state\s+whether.*true\s+or\s+false",
    ],
    "mcq": [
        r"\(a\)\s+",
        r"\ba\)\s+.*\bb\)\s+",
        r"choose\s+the\s+correct",
        r"select\s+the\s+correct",
    ],
    "match_following": [
        r"match\s+the\s+following",
        r"match\s+column",
    ],
    "one_word": [
        r"answer\s+in\s+one\s+word",
        r"one[\s-]word\s+answer",
        r"name\s+the\s+following",
    ],
}


def extract_from_ocr(ocr_data, config=None):
    """Extract question-answer pairs from OCR output.

    Args:
        ocr_data: Dict with job_id and pages list (from OCR worker).
        config: Optional config dict.

    Returns:
        Dict conforming to schemas/extracted_questions.schema.json.
    """
    if config is None:
        config = load_config()

    job_id = ocr_data.get("job_id", "unknown")
    pages = ocr_data.get("pages", [])
    questions = []

    for page in pages:
        page_no = page.get("page_no", 1)
        ocr_text = page.get("ocr_text", "")
        ocr_confidence = page.get("ocr_confidence", 0.0)
        page_questions = _parse_page(ocr_text, page_no, ocr_confidence)
        questions.extend(page_questions)

    return {
        "job_id": job_id,
        "exam_id": ocr_data.get("exam_id", ""),
        "student_id": ocr_data.get("student_id", ""),
        "class": ocr_data.get("class", ""),
        "subject": ocr_data.get("subject", ""),
        "language": ocr_data.get("language", "English"),
        "questions": questions,
    }


def _parse_page(ocr_text, page_no, ocr_confidence):
    """Parse a single OCR page into question records."""
    # Normalize escaped newlines to real newlines
    text = ocr_text.replace("\\\\n", "\n").replace("\\n", "\n")

    # Split into question blocks
    blocks = _split_question_blocks(text)
    questions = []

    for block in blocks:
        q = _parse_question_block(block, page_no, ocr_confidence)
        if q is not None:
            questions.append(q)

    return questions


def _split_question_blocks(text):
    """Split page text into individual question blocks using question number patterns."""
    matches = list(_Q_NUM_RE.finditer(text))
    if not matches:
        # Fallback: try splitting on "Answer:" patterns
        return _split_by_answer_pattern(text)

    blocks = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        q_no = match.group(1)
        block_text = text[start:end].strip()
        blocks.append({"question_no": q_no, "raw_text": block_text})

    return blocks


def _split_by_answer_pattern(text):
    """Fallback splitting when no Q-number pattern found."""
    lines = text.strip().split("\n")
    if not lines:
        return []

    # Return the whole page as one block
    return [{"question_no": "1", "raw_text": text.strip()}]


def _parse_question_block(block, page_no, ocr_confidence):
    """Parse a single question block into a structured record."""
    q_no = block["question_no"]
    raw = block["raw_text"]

    # Extract marks from the question text
    max_marks, marks_text, marks_confidence = _extract_marks(raw)

    # Separate question text and student answer
    question_text, student_answer = _split_question_and_answer(raw)

    if not question_text:
        return None

    # Detect question type
    question_type = _detect_question_type(question_text)

    # Calculate mapping confidence based on structure quality
    mapping_confidence = _calculate_mapping_confidence(
        question_text, student_answer, max_marks
    )

    needs_review = False
    review_reason = None

    if max_marks is None:
        needs_review = True
        review_reason = "Max marks missing or unclear"

    return {
        "question_no": q_no,
        "question_text": question_text.strip(),
        "student_answer": (student_answer or "").strip(),
        "question_type": question_type,
        "max_marks": max_marks,
        "marks_text_detected": marks_text,
        "marks_confidence": marks_confidence,
        "ocr_confidence": ocr_confidence,
        "mapping_confidence": mapping_confidence,
        "page_no": page_no,
        "needs_review": needs_review,
        "review_reason": review_reason,
    }


def _extract_marks(text):
    """Extract max marks from question text.

    Returns:
        Tuple of (max_marks, marks_text_detected, confidence).
    """
    for pattern in _MARKS_PATTERNS:
        match = pattern.search(text)
        if match:
            try:
                marks = int(match.group(1))
                if marks > 0:
                    marks_text = match.group(0)
                    confidence = _marks_pattern_confidence(pattern, marks_text)
                    return marks, marks_text, confidence
            except (ValueError, IndexError):
                continue

    return None, None, None


def _marks_pattern_confidence(pattern, marks_text):
    """Assign confidence to a marks extraction based on the pattern used."""
    text_lower = marks_text.lower()
    if "mark" in text_lower:
        return 0.95  # Explicit "Marks" label
    if marks_text.startswith("[") or marks_text.startswith("("):
        return 0.85  # Bracketed number
    return 0.70  # Bare number pattern


def _split_question_and_answer(raw_text):
    """Split a question block into question text and student answer."""
    # Try "Answer:" pattern
    answer_match = re.search(
        r"\n\s*(?:Answer|Ans|A)\s*[:\-]\s*(.+)",
        raw_text,
        re.IGNORECASE | re.DOTALL,
    )

    if answer_match:
        question_part = raw_text[: answer_match.start()].strip()
        answer_part = answer_match.group(1).strip()
        # Clean marks text from question part
        question_part = _clean_marks_from_text(question_part)
        return question_part, answer_part

    # No answer separator found — entire block is question, no answer
    question_part = _clean_marks_from_text(raw_text)
    return question_part, ""


def _clean_marks_from_text(text):
    """Remove marks indicators from question text for cleaner output."""
    # Remove patterns like [3 Marks], (2 Marks) etc. from end of text
    text = re.sub(r"\s*\[\d+\s*[Mm]arks?\]\s*$", "", text)
    text = re.sub(r"\s*\(\d+\s*[Mm]arks?\)\s*$", "", text)
    return text.strip()


def _detect_question_type(question_text):
    """Detect question type from question text using keyword patterns."""
    text_lower = question_text.lower()

    for q_type, patterns in _TYPE_KEYWORDS.items():
        for pattern in patterns:
            if re.search(pattern, text_lower):
                return q_type

    # Heuristic: short questions are likely short_answer
    word_count = len(question_text.split())
    if word_count <= 15:
        return "short_answer"

    return "long_answer"


def _calculate_mapping_confidence(question_text, student_answer, max_marks):
    """Calculate confidence that the question/answer/marks mapping is correct."""
    score = 0.5  # Base confidence

    if question_text and len(question_text) > 5:
        score += 0.2  # Question text looks reasonable

    if student_answer and len(student_answer) > 0:
        score += 0.15  # Student answer is present

    if max_marks is not None and max_marks > 0:
        score += 0.15  # Marks are present

    return min(round(score, 2), 1.0)
