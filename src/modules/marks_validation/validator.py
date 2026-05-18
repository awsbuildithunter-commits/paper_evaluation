"""Validate extracted max marks before evaluation."""

from src.common.config import load_config


def validate_marks(extracted_data, config=None):
    """Validate extracted max marks for all questions.

    Args:
        extracted_data: Dict with job_id, questions list, etc.
        config: Optional config dict. Uses default if not provided.

    Returns:
        Dict with validated questions and validation summary.
    """
    if config is None:
        config = load_config()

    thresholds = config["confidence_thresholds"]
    validated_questions = []
    total_extracted_marks = 0
    review_count = 0

    for question in extracted_data["questions"]:
        result = _validate_question_marks(question, thresholds)
        validated_questions.append(result)
        if result["max_marks"] is not None:
            total_extracted_marks += result["max_marks"]
        if result["needs_review"]:
            review_count += 1

    return {
        "job_id": extracted_data["job_id"],
        "questions": validated_questions,
        "validation_summary": {
            "total_questions": len(validated_questions),
            "total_extracted_marks": total_extracted_marks,
            "needs_review_count": review_count,
            "status": "needs_review" if review_count > 0 else "validated",
        },
    }


def _validate_question_marks(question, thresholds):
    """Validate marks for a single question.

    Confidence policy:
        >= 0.85: Use directly
        0.70 - 0.84: Use but flag
        < 0.70: Needs review
        Missing/null: Needs review
    """
    result = dict(question)
    max_marks = question.get("max_marks")
    marks_confidence = question.get("marks_confidence")
    review_reasons = []

    if max_marks is None:
        result["needs_review"] = True
        review_reasons.append("Max marks missing")
    elif not isinstance(max_marks, (int, float)):
        result["needs_review"] = True
        review_reasons.append("Max marks not numeric")
    elif max_marks <= 0:
        result["needs_review"] = True
        review_reasons.append("Max marks must be greater than 0")
    else:
        if marks_confidence is None:
            result["needs_review"] = True
            review_reasons.append("Marks confidence missing")
        elif marks_confidence < thresholds["marks_needs_review_below"]:
            result["needs_review"] = True
            review_reasons.append(
                f"Marks confidence too low ({marks_confidence:.2f} < {thresholds['marks_needs_review_below']})"
            )
        elif marks_confidence < thresholds["marks_flag_below"]:
            result["needs_review"] = False
            result["marks_flagged"] = True
        else:
            result["needs_review"] = False

    if review_reasons:
        result["review_reason"] = "; ".join(review_reasons)

    return result
