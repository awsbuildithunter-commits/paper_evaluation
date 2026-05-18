"""Build report-ready JSON from validated evaluation results."""


def build_report_input(validated_results, extracted_data):
    """Convert validated evaluation into final report-ready JSON.

    Args:
        validated_results: Dict from awarded_marks_validation with questions list.
        extracted_data: Original extracted data with job metadata.

    Returns:
        Dict matching schemas/evaluation_result.schema.json.
    """
    questions = validated_results.get("questions", [])

    total_marks = 0
    marks_obtained = 0
    needs_review_count = 0
    weak_topics = []
    report_questions = []

    for q in questions:
        max_m = q.get("max_marks") or 0
        awarded_m = q.get("awarded_marks") or 0
        total_marks += max_m
        marks_obtained += awarded_m

        if q.get("needs_review"):
            needs_review_count += 1

        weak_topic = q.get("weak_topic")
        if weak_topic and weak_topic not in weak_topics:
            weak_topics.append(weak_topic)

        report_questions.append({
            "question_no": q.get("question_no"),
            "question_text": q.get("question_text"),
            "student_answer": q.get("student_answer"),
            "question_type": q.get("question_type"),
            "max_marks": max_m,
            "awarded_marks": awarded_m,
            "correctness": q.get("correctness"),
            "matched_key_points": q.get("matched_key_points", []),
            "missing_key_points": q.get("missing_key_points", []),
            "ai_comment": q.get("ai_comment", ""),
            "improvement_area": q.get("improvement_area", ""),
            "weak_topic": weak_topic,
            "overall_confidence": q.get("overall_confidence", 0.0),
            "needs_review": q.get("needs_review", False),
            "review_reason": q.get("review_reason"),
        })

    percentage = round(marks_obtained / total_marks * 100, 1) if total_marks > 0 else 0.0
    evaluation_status = "completed_with_review" if needs_review_count > 0 else "completed"

    return {
        "job_id": extracted_data.get("job_id"),
        "exam_id": extracted_data.get("exam_id"),
        "student_id": extracted_data.get("student_id"),
        "evaluation_status": evaluation_status,
        "questions": report_questions,
        "summary": {
            "total_marks": total_marks,
            "marks_obtained": marks_obtained,
            "percentage": percentage,
            "needs_review_questions": needs_review_count,
        },
        "weak_topics": weak_topics,
    }
