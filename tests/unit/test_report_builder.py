"""Unit tests for report input builder module."""

import pytest
from src.modules.report_input.builder import build_report_input


def _make_validated_results():
    return {
        "job_id": "JOB_001",
        "questions": [
            {
                "question_no": "1",
                "question_text": "Fill blank",
                "student_answer": "sunlight",
                "question_type": "fill_blank",
                "max_marks": 1,
                "awarded_marks": 1,
                "correctness": "correct",
                "matched_key_points": [],
                "missing_key_points": [],
                "ai_comment": "Correct.",
                "improvement_area": "",
                "weak_topic": None,
                "overall_confidence": 0.9,
                "needs_review": False,
                "review_reason": None,
            },
            {
                "question_no": "2",
                "question_text": "What is X?",
                "student_answer": "answer",
                "question_type": "short_answer",
                "max_marks": 3,
                "awarded_marks": 1.5,
                "correctness": "partially_correct",
                "matched_key_points": ["a"],
                "missing_key_points": ["b", "c"],
                "ai_comment": "Partial.",
                "improvement_area": "Include b and c.",
                "weak_topic": "Photosynthesis",
                "overall_confidence": 0.75,
                "needs_review": True,
                "review_reason": "KB confidence low",
            },
        ],
    }


def _make_extracted_data():
    return {
        "job_id": "JOB_001",
        "exam_id": "EXAM_001",
        "student_id": "STU_001",
    }


class TestBuildReportInput:
    def test_basic_structure(self):
        report = build_report_input(_make_validated_results(), _make_extracted_data())
        assert report["job_id"] == "JOB_001"
        assert report["exam_id"] == "EXAM_001"
        assert report["student_id"] == "STU_001"
        assert "questions" in report
        assert "summary" in report

    def test_summary_marks_calculated(self):
        report = build_report_input(_make_validated_results(), _make_extracted_data())
        summary = report["summary"]
        assert summary["total_marks"] == 4
        assert summary["marks_obtained"] == 2.5
        assert summary["percentage"] == 62.5

    def test_needs_review_count(self):
        report = build_report_input(_make_validated_results(), _make_extracted_data())
        assert report["summary"]["needs_review_questions"] == 1

    def test_evaluation_status_with_review(self):
        report = build_report_input(_make_validated_results(), _make_extracted_data())
        assert report["evaluation_status"] == "completed_with_review"

    def test_evaluation_status_no_review(self):
        validated = _make_validated_results()
        validated["questions"][1]["needs_review"] = False
        report = build_report_input(validated, _make_extracted_data())
        assert report["evaluation_status"] == "completed"

    def test_weak_topics_collected(self):
        report = build_report_input(_make_validated_results(), _make_extracted_data())
        assert "Photosynthesis" in report["weak_topics"]

    def test_question_fields_preserved(self):
        report = build_report_input(_make_validated_results(), _make_extracted_data())
        q = report["questions"][0]
        assert q["question_no"] == "1"
        assert q["awarded_marks"] == 1
        assert q["correctness"] == "correct"

    def test_zero_total_marks_gives_zero_percentage(self):
        validated = {"questions": []}
        report = build_report_input(validated, {"job_id": "TEST"})
        assert report["summary"]["percentage"] == 0.0
