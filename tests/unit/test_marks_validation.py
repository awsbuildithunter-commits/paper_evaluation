"""Unit tests for marks validation module."""

import pytest
from src.modules.marks_validation.validator import validate_marks, _validate_question_marks

THRESHOLDS = {
    "marks_needs_review_below": 0.7,
    "marks_flag_below": 0.85,
}


def _make_question(**kwargs):
    base = {
        "question_no": "1",
        "question_text": "Sample question?",
        "student_answer": "Sample answer",
        "question_type": "short_answer",
        "max_marks": 3,
        "marks_confidence": 0.92,
        "needs_review": False,
        "review_reason": None,
    }
    base.update(kwargs)
    return base


class TestValidateQuestionMarks:
    def test_clear_max_marks_should_pass(self):
        q = _make_question(max_marks=3, marks_confidence=0.92)
        result = _validate_question_marks(q, THRESHOLDS)
        assert result["needs_review"] is False

    def test_missing_max_marks_should_need_review(self):
        q = _make_question(max_marks=None, marks_confidence=None)
        result = _validate_question_marks(q, THRESHOLDS)
        assert result["needs_review"] is True
        assert "Max marks missing" in result["review_reason"]

    def test_low_marks_confidence_should_need_review(self):
        q = _make_question(max_marks=3, marks_confidence=0.50)
        result = _validate_question_marks(q, THRESHOLDS)
        assert result["needs_review"] is True
        assert "Marks confidence too low" in result["review_reason"]

    def test_medium_marks_confidence_should_pass_with_flag(self):
        """Confidence 0.70-0.84 should pass but be flagged."""
        q = _make_question(max_marks=3, marks_confidence=0.75)
        result = _validate_question_marks(q, THRESHOLDS)
        assert result["needs_review"] is False
        assert result.get("marks_flagged") is True

    def test_zero_max_marks_should_need_review(self):
        q = _make_question(max_marks=0, marks_confidence=0.95)
        result = _validate_question_marks(q, THRESHOLDS)
        assert result["needs_review"] is True

    def test_negative_max_marks_should_need_review(self):
        q = _make_question(max_marks=-1, marks_confidence=0.95)
        result = _validate_question_marks(q, THRESHOLDS)
        assert result["needs_review"] is True

    def test_missing_confidence_with_valid_marks_needs_review(self):
        q = _make_question(max_marks=3, marks_confidence=None)
        result = _validate_question_marks(q, THRESHOLDS)
        assert result["needs_review"] is True
        assert "Marks confidence missing" in result["review_reason"]


class TestValidateMarks:
    def test_sample_3_questions_all_pass(self):
        data = {
            "job_id": "JOB_001",
            "questions": [
                _make_question(question_no="1", max_marks=1, marks_confidence=0.95),
                _make_question(question_no="2", max_marks=3, marks_confidence=0.92),
                _make_question(question_no="3", max_marks=1, marks_confidence=0.96),
            ],
        }
        result = validate_marks(data)
        assert result["validation_summary"]["status"] == "validated"
        assert result["validation_summary"]["total_extracted_marks"] == 5
        assert result["validation_summary"]["needs_review_count"] == 0

    def test_missing_marks_case_needs_review(self):
        data = {
            "job_id": "JOB_002",
            "questions": [
                _make_question(question_no="1", max_marks=None, marks_confidence=None),
            ],
        }
        result = validate_marks(data)
        assert result["validation_summary"]["status"] == "needs_review"
        assert result["validation_summary"]["needs_review_count"] == 1
