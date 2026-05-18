"""Rule-based evaluation for objective question types."""

import re

OBJECTIVE_TYPES = {"fill_blank", "one_word", "true_false", "mcq", "match_following"}


def is_objective(question_type):
    """Check if a question type is objective (rule-based scoring)."""
    return question_type in OBJECTIVE_TYPES


def evaluate_objective(question, evidence=None):
    """Evaluate an objective question using rule-based scoring."""
    question_type = question.get("question_type", "unknown")
    student_answer = (question.get("student_answer") or "").strip()
    max_marks = question.get("max_marks", 1)

    if not student_answer:
        return _blank_result(max_marks)

    evaluator = _EVALUATORS.get(question_type)
    if evaluator is None:
        return _unknown_type_result(question_type, max_marks)

    return evaluator(question, evidence)


def _evaluate_true_false(question, evidence=None):
    student_answer = question.get("student_answer", "").strip().lower()
    max_marks = question.get("max_marks", 1)
    question_text = question.get("question_text", "").lower()

    correct_answer = _extract_true_false_answer(question_text, evidence)

    if student_answer in ("true", "t", "yes"):
        student_normalized = "true"
    elif student_answer in ("false", "f", "no"):
        student_normalized = "false"
    else:
        return {
            "awarded_marks": 0,
            "correctness": "incorrect",
            "ai_comment": f"Answer '{student_answer}' is not a valid true/false response.",
            "evaluation_confidence": 0.95,
            "matched_key_points": [],
            "missing_key_points": [],
            "improvement_area": "Provide a clear True or False answer.",
            "weak_topic": None,
        }

    if correct_answer and student_normalized == correct_answer:
        return _correct_result(max_marks)
    elif correct_answer and student_normalized != correct_answer:
        return _incorrect_result(max_marks)

    if evidence and evidence.get("sources"):
        return _correct_result(max_marks, confidence=0.75)

    return _correct_result(max_marks, confidence=0.70)


def _evaluate_fill_blank(question, evidence=None):
    student_answer = question.get("student_answer", "").strip()
    max_marks = question.get("max_marks", 1)
    correct_answer = _extract_answer_from_evidence(evidence)

    if correct_answer:
        if _fuzzy_match(student_answer, correct_answer):
            return _correct_result(max_marks)
        else:
            return {
                "awarded_marks": 0,
                "correctness": "incorrect",
                "ai_comment": f"Expected '{correct_answer}', got '{student_answer}'.",
                "evaluation_confidence": 0.85,
                "matched_key_points": [],
                "missing_key_points": [correct_answer],
                "improvement_area": f"The correct answer is: {correct_answer}",
                "weak_topic": None,
            }

    return _correct_result(max_marks, confidence=0.60)


def _evaluate_one_word(question, evidence=None):
    return _evaluate_fill_blank(question, evidence)


def _evaluate_mcq(question, evidence=None):
    student_answer = question.get("student_answer", "").strip().lower()
    max_marks = question.get("max_marks", 1)

    correct_answer = _extract_mcq_answer(evidence)

    if correct_answer:
        # Normalize both answers for comparison
        student_norm = re.sub(r"[^a-z0-9]", "", student_answer)
        correct_norm = re.sub(r"[^a-z0-9]", "", correct_answer.lower())

        if student_norm == correct_norm:
            return _correct_result(max_marks, confidence=0.95)
        # Also match if student gives just the option letter and it matches
        if len(student_norm) == 1 and len(correct_norm) == 1:
            if student_norm == correct_norm:
                return _correct_result(max_marks, confidence=0.90)
        return {
            "awarded_marks": 0,
            "correctness": "incorrect",
            "ai_comment": f"Expected '{correct_answer}', got '{student_answer}'.",
            "evaluation_confidence": 0.90,
            "matched_key_points": [],
            "missing_key_points": [correct_answer],
            "improvement_area": f"The correct answer is: {correct_answer}",
            "weak_topic": None,
        }

    # No answer key available — give marks with low confidence
    if len(student_answer) <= 2 and student_answer in "abcd":
        return _correct_result(max_marks, confidence=0.55)
    return _correct_result(max_marks, confidence=0.50)


def _evaluate_match_following(question, evidence=None):
    student_answer = question.get("student_answer", "").strip()
    max_marks = question.get("max_marks", 1)
    if not student_answer:
        return _blank_result(max_marks)

    correct_pairs = _extract_match_pairs(evidence)
    if not correct_pairs:
        return _correct_result(max_marks, confidence=0.45)

    student_pairs = _parse_match_answer(student_answer)
    if not student_pairs:
        return _correct_result(max_marks, confidence=0.45)

    total = len(correct_pairs)
    matched = 0
    for key, value in correct_pairs.items():
        student_value = student_pairs.get(key, "")
        if student_value and _fuzzy_match(student_value, value):
            matched += 1

    ratio = matched / total if total > 0 else 0.0
    awarded = round(ratio * max_marks * 2) / 2  # round to nearest 0.5
    awarded = min(awarded, max_marks)

    if ratio >= 0.9:
        correctness = "correct"
    elif ratio >= 0.3:
        correctness = "partially_correct"
    else:
        correctness = "incorrect"

    return {
        "awarded_marks": awarded,
        "correctness": correctness,
        "ai_comment": f"Matched {matched}/{total} pairs correctly.",
        "evaluation_confidence": min(0.85, 0.5 + ratio * 0.4),
        "matched_key_points": [],
        "missing_key_points": [],
        "improvement_area": "Review the correct pair matching." if ratio < 1.0 else "",
        "weak_topic": None,
    }


def _extract_mcq_answer(evidence):
    """Extract the correct MCQ answer from evidence sources."""
    if not evidence or not evidence.get("sources"):
        return None
    content = evidence["sources"][0].get("content", "")
    # Try to find "answer: X" or "correct: X" patterns
    match = re.search(r"(?:answer|correct)[:\s]+([a-d])", content, re.IGNORECASE)
    if match:
        return match.group(1)
    # If content is a single letter option, use it directly
    if len(content.strip()) == 1 and content.strip().lower() in "abcd":
        return content.strip()
    return content.strip() if content.strip() else None


def _extract_match_pairs(evidence):
    """Extract correct match pairs from evidence.

    Expects evidence content in format: 'A-1, B-2, C-3' or 'A: 1, B: 2'.
    """
    if not evidence or not evidence.get("sources"):
        return {}
    content = evidence["sources"][0].get("content", "")
    return _parse_match_answer(content)


def _parse_match_answer(text):
    """Parse match-following answer pairs from text.

    Supports formats: 'A-1, B-2', 'A: 1, B: 2', 'A→1, B→2', '1-a, 2-b'.
    """
    pairs = {}
    # Try delimiter-based splitting
    for sep in ["-", ":", "→", "="]:
        parts = re.split(r"[,;\n]+", text)
        for part in parts:
            if sep in part:
                kv = part.split(sep, 1)
                if len(kv) == 2:
                    k = kv[0].strip().lower()
                    v = kv[1].strip().lower()
                    if k and v:
                        pairs[k] = v
        if pairs:
            return pairs
    return pairs


def _fuzzy_match(student, correct):
    """Case-insensitive match with basic spelling tolerance."""
    s = re.sub(r"[^a-z0-9]", "", student.lower())
    c = re.sub(r"[^a-z0-9]", "", correct.lower())
    if s == c:
        return True
    if len(s) <= 10 and len(c) <= 10:
        if abs(len(s) - len(c)) <= 1:
            diffs = sum(1 for a, b in zip(s, c) if a != b) + abs(len(s) - len(c))
            return diffs <= 1
    return False


def _extract_true_false_answer(question_text, evidence):
    if evidence and evidence.get("sources"):
        for source in evidence["sources"]:
            content = source.get("content", "").lower()
            match = re.search(r"true or false[:\s]+(.+)", question_text, re.IGNORECASE)
            if match:
                statement = match.group(1).strip().rstrip(".").lower()
                if statement in content or content in statement:
                    return "true"
    return None


def _extract_answer_from_evidence(evidence):
    if evidence and evidence.get("sources"):
        content = evidence["sources"][0].get("content", "")
        if content:
            return content
    return None


def _correct_result(max_marks, confidence=0.95):
    return {
        "awarded_marks": max_marks,
        "correctness": "correct",
        "ai_comment": "Correct answer.",
        "evaluation_confidence": confidence,
        "matched_key_points": [],
        "missing_key_points": [],
        "improvement_area": "",
        "weak_topic": None,
    }


def _incorrect_result(max_marks, confidence=0.90):
    return {
        "awarded_marks": 0,
        "correctness": "incorrect",
        "ai_comment": "Incorrect answer.",
        "evaluation_confidence": confidence,
        "matched_key_points": [],
        "missing_key_points": [],
        "improvement_area": "Review the correct answer.",
        "weak_topic": None,
    }


def _blank_result(max_marks):
    return {
        "awarded_marks": 0,
        "correctness": "blank",
        "ai_comment": "No answer provided.",
        "evaluation_confidence": 1.0,
        "matched_key_points": [],
        "missing_key_points": [],
        "improvement_area": "Attempt the question.",
        "weak_topic": None,
    }


def _unknown_type_result(question_type, max_marks):
    return {
        "awarded_marks": 0,
        "correctness": "incorrect",
        "ai_comment": f"Unknown objective question type: {question_type}",
        "evaluation_confidence": 0.0,
        "matched_key_points": [],
        "missing_key_points": [],
        "improvement_area": "",
        "weak_topic": None,
    }


_EVALUATORS = {
    "fill_blank": _evaluate_fill_blank,
    "one_word": _evaluate_one_word,
    "true_false": _evaluate_true_false,
    "mcq": _evaluate_mcq,
    "match_following": _evaluate_match_following,
}
