"""Unit tests for awarded marks validation module."""

import pytest
from src.modules.awarded_marks_validation.validator import (
    _validate_single,
    calculate_overall_confidence,
)

THRESHOLDS = {
    "ocr_needs_review_below": 0.6,
    "mapping_needs_review_below": 0.7,
    "marks_needs_review_below": 0.7,
    "kb_needs_review_below": 0.6,
    "evaluation_needs_review_below": 0.7,
}


def _make_result(**kwargs):
    base = {
        "question_no": "1",
        "question_type": "short_answer",
        "max_marks": 3,
        "awarded_marks": 2,
        "correctness": "partially_correct",
        "evaluation_confidence": 0.80,
        "kb_confidence": 0.88,
    }
    base.update(kwargs)
    return base


def _make_original(**kwargs):
    base = {
        "question_no": "1",
        "ocr_confidence": 0.90,
        "mapping_confidence": 0.91,
        "marks_confidence": 0.92,
    }
    base.update(kwargs)
    return base


class TestCalculateOverallConfidence:
    def test_formula_correctness(self):
        # ocr * 0.30 + mapping * 0.25 + kb * 0.25 + eval * 0.20
        result = calculate_overall_confidence(
            ocr_conf=0.9, mapping_conf=0.9, kb_conf=0.9, eval_conf=0.9
        )
        assert abs(result - 0.9) < 0.001

    def test_zero_confidence(self):
        result = calculate_overall_confidence(0, 0, 0, 0)
        assert result == 0.0


class TestValidateSingle:
    def test_awarded_below_max_should_pass(self):
        result = _validate_single(
            _make_result(awarded_marks=2, max_marks=3),
            _make_original(),
            THRESHOLDS,
        )
        assert result["validation_status"] == "valid"
        assert result["awarded_marks"] == 2

    def test_awarded_equal_max_should_pass(self):
        result = _validate_single(
            _make_result(awarded_marks=3, max_marks=3, correctness="correct"),
            _make_original(),
            THRESHOLDS,
        )
        assert result["validation_status"] == "valid"
        assert result["awarded_marks"] == 3

    def test_awarded_exceeds_max_should_clamp(self):
        result = _validate_single(
            _make_result(awarded_marks=5, max_marks=3),
            _make_original(),
            THRESHOLDS,
        )
        assert result["validation_status"] == "clamped"
        assert result["awarded_marks"] == 3

    def test_blank_answer_with_full_marks_should_fail(self):
        result = _validate_single(
            _make_result(awarded_marks=3, max_marks=3, correctness="blank"),
            _make_original(),
            THRESHOLDS,
        )
        assert result["validation_status"] == "invalid"
        assert result["awarded_marks"] == 0

    def test_unreadable_answer_with_full_marks_should_fail(self):
        result = _validate_single(
            _make_result(awarded_marks=3, max_marks=3, correctness="unreadable"),
            _make_original(),
            THRESHOLDS,
        )
        assert result["validation_status"] == "invalid"
        assert result["awarded_marks"] == 0

    def test_negative_awarded_marks_should_fail(self):
        result = _validate_single(
            _make_result(awarded_marks=-1, max_marks=3),
            _make_original(),
            THRESHOLDS,
        )
        assert result["validation_status"] == "invalid"
        assert result["awarded_marks"] == 0
