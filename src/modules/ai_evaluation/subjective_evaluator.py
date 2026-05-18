"""AI evaluation for subjective questions using NCERT evidence.

Supports two modes:
- Mock mode (default): key-point matching against NCERT evidence.
- LLM mode: sends a rendered prompt to an AI provider for evaluation.
"""

import re

from src.modules.ai_evaluation.providers import create_provider, parse_ai_response
from src.modules.ai_evaluation.prompt_renderer import render_subjective_prompt

SUBJECTIVE_TYPES = {"short_answer", "long_answer", "diagram", "table", "unknown"}


def is_subjective(question_type):
    """Check if a question type requires subjective (AI) evaluation."""
    return question_type in SUBJECTIVE_TYPES


def evaluate_subjective(question, evidence, config=None):
    """Evaluate a subjective question.

    Uses the configured AI provider when available. Falls back to key-point
    matching against NCERT evidence when using the mock provider.
    """
    student_answer = (question.get("student_answer") or "").strip()
    max_marks = question.get("max_marks") or 0

    if not student_answer:
        return _blank_result(max_marks)

    # Try LLM provider if configured (non-mock)
    provider = create_provider(config)
    if provider.name != "mock":
        return _evaluate_with_provider(
            provider, question, evidence, config
        )

    # Mock mode: use key-point matching
    key_points = _extract_key_points(evidence)

    if not key_points:
        return {
            "awarded_marks": 0,
            "correctness": "incorrect",
            "matched_key_points": [],
            "missing_key_points": [],
            "ai_comment": "Insufficient evidence to evaluate. Needs manual review.",
            "improvement_area": "",
            "weak_topic": None,
            "evaluation_confidence": 0.3,
        }

    matched, missing = _match_key_points(student_answer, key_points)

    coverage = len(matched) / len(key_points) if key_points else 0.0
    awarded_marks = min(round(coverage * max_marks, 1), max_marks)
    awarded_marks = round(awarded_marks * 2) / 2  # round to nearest 0.5

    if coverage >= 0.8:
        correctness = "correct"
    elif coverage >= 0.3:
        correctness = "partially_correct"
    else:
        correctness = "incorrect"

    comment = _build_comment(matched, missing, coverage)

    weak_topic = None
    if coverage < 0.8 and evidence and evidence.get("sources"):
        weak_topic = evidence["sources"][0].get("topic")

    improvement_area = f"Include: {', '.join(missing)}." if missing else ""

    return {
        "awarded_marks": awarded_marks,
        "correctness": correctness,
        "matched_key_points": matched,
        "missing_key_points": missing,
        "ai_comment": comment,
        "improvement_area": improvement_area,
        "weak_topic": weak_topic,
        "evaluation_confidence": min(0.85, 0.5 + coverage * 0.4),
    }


def _evaluate_with_provider(provider, question, evidence, config):
    """Evaluate using an LLM provider with the subjective evaluation prompt."""
    class_level = config.get("class", "") if config else ""
    subject = config.get("subject", "") if config else ""
    max_marks = question.get("max_marks") or 0

    try:
        prompt = render_subjective_prompt(
            question, evidence, class_level, subject
        )
        result = provider.evaluate(prompt, config)

        # Ensure awarded_marks doesn't exceed max_marks
        if result.get("awarded_marks", 0) > max_marks:
            result["awarded_marks"] = max_marks

        return result

    except Exception:
        # Fallback to key-point matching on provider failure
        return evaluate_subjective(question, evidence, config={"ai_provider": "mock"})


def _extract_key_points(evidence):
    key_points = []
    if not evidence or not evidence.get("sources"):
        return key_points
    for source in evidence["sources"]:
        content = source.get("content", "")
        if content:
            parts = re.split(r",\s*|\s+and\s+", content)
            for part in parts:
                part = part.strip().rstrip(".")
                if len(part) > 2:
                    key_points.append(part)
    return key_points


def _match_key_points(student_answer, key_points):
    answer_lower = student_answer.lower()
    matched, missing = [], []
    for point in key_points:
        words = [w for w in point.lower().split() if len(w) > 3]
        if not words:
            matched.append(point)
            continue
        match_count = sum(1 for w in words if w in answer_lower)
        if match_count / len(words) >= 0.5:
            matched.append(point)
        else:
            missing.append(point)
    return matched, missing


def _build_comment(matched, missing, coverage):
    if coverage >= 0.8:
        return "Good answer covering the key concepts."
    elif coverage >= 0.5:
        comment = "The answer is partially correct."
        if matched:
            comment += f" Mentions: {', '.join(matched[:3])}."
        if missing:
            comment += f" Missing: {', '.join(missing[:3])}."
        return comment
    elif coverage > 0:
        return f"The answer covers only some points. Missing: {', '.join(missing[:3])}."
    return "The answer does not address the key concepts."


def _blank_result(max_marks):
    return {
        "awarded_marks": 0,
        "correctness": "blank",
        "matched_key_points": [],
        "missing_key_points": [],
        "ai_comment": "No answer provided.",
        "improvement_area": "Attempt the question.",
        "weak_topic": None,
        "evaluation_confidence": 1.0,
    }
