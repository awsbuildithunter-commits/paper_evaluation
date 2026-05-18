"""Validate AI-awarded marks and calculate overall confidence."""

from src.common.config import load_config, CONFIDENCE_WEIGHTS


def validate_awarded_marks(evaluation_results, extracted_data, config=None):
    """Validate awarded marks for all evaluated questions.

    Args:
        evaluation_results: List of evaluation result dicts from AI evaluator.
        extracted_data: Original extracted data dict (for confidence values).
        config: Optional config dict.

    Returns:
        Dict with validated results and validation summary.
    """
    if config is None:
        config = load_config()

    thresholds = config["confidence_thresholds"]
    original_questions = {
        q["question_no"]: q for q in extracted_data.get("questions", [])
    }

    validated = []
    review_count = 0

    for result in evaluation_results:
        q_no = result.get("question_no", "")
        original = original_questions.get(q_no, {})
        validated_result = _validate_single(result, original, thresholds)
        validated.append(validated_result)
        if validated_result.get("needs_review"):
            review_count += 1

    return {
        "job_id": extracted_data.get("job_id"),
        "questions": validated,
        "validation_summary": {
            "total_questions": len(validated),
            "needs_review_count": review_count,
            "status": "needs_review" if review_count > 0 else "validated",
        },
    }


def _validate_single(result, original_question, thresholds):
    """Validate a single question's awarded marks."""
    validated = dict(result)
    awarded = result.get("awarded_marks")
    max_marks = result.get("max_marks")
    correctness = result.get("correctness", "")
    review_reasons = []
    validation_status = "valid"

    if awarded is None or not isinstance(awarded, (int, float)):
        review_reasons.append("Awarded marks not numeric")
        validation_status = "invalid"
        validated["awarded_marks"] = 0
    elif awarded < 0:
        review_reasons.append("Awarded marks negative")
        validation_status = "invalid"
        validated["awarded_marks"] = 0
    elif max_marks is not None and awarded > max_marks:
        review_reasons.append(
            f"Awarded marks ({awarded}) exceed max marks ({max_marks})"
        )
        validation_status = "clamped"
        validated["awarded_marks"] = max_marks

    if correctness in ("blank", "unreadable") and awarded == max_marks and max_marks and max_marks > 0:
        review_reasons.append(f"Full marks awarded for {correctness} answer")
        validation_status = "invalid"
        validated["awarded_marks"] = 0

    ocr_conf = original_question.get("ocr_confidence") or 0.0
    mapping_conf = original_question.get("mapping_confidence") or 0.0
    marks_conf = original_question.get("marks_confidence") or 0.0
    kb_conf = result.get("kb_confidence", 0.0)
    eval_conf = result.get("evaluation_confidence", 0.0)

    overall_confidence = calculate_overall_confidence(
        ocr_conf, mapping_conf, kb_conf, eval_conf
    )

    validated["ocr_confidence"] = ocr_conf
    validated["mapping_confidence"] = mapping_conf
    validated["marks_confidence"] = marks_conf
    validated["kb_confidence"] = kb_conf
    validated["evaluation_confidence"] = eval_conf
    validated["overall_confidence"] = round(overall_confidence, 4)
    validated["validation_status"] = validation_status

    if ocr_conf < thresholds["ocr_needs_review_below"]:
        review_reasons.append(f"OCR confidence low ({ocr_conf:.2f})")
    if mapping_conf < thresholds["mapping_needs_review_below"]:
        review_reasons.append(f"Mapping confidence low ({mapping_conf:.2f})")
    if marks_conf < thresholds["marks_needs_review_below"]:
        review_reasons.append(f"Marks confidence low ({marks_conf:.2f})")
    if kb_conf < thresholds["kb_needs_review_below"]:
        review_reasons.append(f"KB confidence low ({kb_conf:.2f})")
    if eval_conf < thresholds["evaluation_needs_review_below"]:
        review_reasons.append(f"Evaluation confidence low ({eval_conf:.2f})")

    validated["needs_review"] = len(review_reasons) > 0
    validated["review_reason"] = "; ".join(review_reasons) if review_reasons else None

    return validated


def calculate_overall_confidence(ocr_conf, mapping_conf, kb_conf, eval_conf):
    """Calculate overall confidence using weighted formula.

    Formula from docs/CONFIDENCE_RULES.md:
        overall = ocr * 0.30 + mapping * 0.25 + kb * 0.25 + eval * 0.20
    """
    return (
        ocr_conf * CONFIDENCE_WEIGHTS["ocr_confidence"]
        + mapping_conf * CONFIDENCE_WEIGHTS["mapping_confidence"]
        + kb_conf * CONFIDENCE_WEIGHTS["kb_confidence"]
        + eval_conf * CONFIDENCE_WEIGHTS["evaluation_confidence"]
    )
