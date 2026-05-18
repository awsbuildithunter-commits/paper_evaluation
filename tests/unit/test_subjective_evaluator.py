"""Unit tests for subjective evaluator module."""

import pytest
from src.modules.ai_evaluation.subjective_evaluator import (
    evaluate_subjective,
    is_subjective,
    _extract_key_points,
    _match_key_points,
    _build_comment,
)


def _make_question(**kwargs):
    base = {
        "question_no": "2",
        "question_text": "What is photosynthesis?",
        "student_answer": "Plants make food using sunlight.",
        "question_type": "short_answer",
        "max_marks": 3,
    }
    base.update(kwargs)
    return base


def _make_evidence(**kwargs):
    base = {
        "question_no": "2",
        "kb_confidence": 0.88,
        "sources": [
            {
                "kb_chunk_id": "KB_001",
                "content": "Green plants make food using sunlight, carbon dioxide, water and chlorophyll.",
                "topic": "Photosynthesis",
            }
        ],
    }
    base.update(kwargs)
    return base


class TestIsSubjective:
    def test_short_answer_is_subjective(self):
        assert is_subjective("short_answer") is True

    def test_long_answer_is_subjective(self):
        assert is_subjective("long_answer") is True

    def test_diagram_is_subjective(self):
        assert is_subjective("diagram") is True

    def test_table_is_subjective(self):
        assert is_subjective("table") is True

    def test_unknown_is_subjective(self):
        assert is_subjective("unknown") is True

    def test_fill_blank_is_not_subjective(self):
        assert is_subjective("fill_blank") is False

    def test_mcq_is_not_subjective(self):
        assert is_subjective("mcq") is False


class TestEvaluateSubjective:
    def test_blank_answer_returns_blank(self):
        q = _make_question(student_answer="")
        result = evaluate_subjective(q, _make_evidence())
        assert result["correctness"] == "blank"
        assert result["awarded_marks"] == 0
        assert result["evaluation_confidence"] == 1.0

    def test_partial_answer_gives_partial_marks(self):
        # "sunlight and water" matches 2/4 key points (coverage 0.5) -> partially_correct
        q = _make_question(student_answer="Plants make food using sunlight and water.")
        evidence = _make_evidence()
        result = evaluate_subjective(q, evidence)
        assert result["correctness"] in ("partially_correct", "correct")
        assert 0 < result["awarded_marks"] <= 3
        assert len(result["matched_key_points"]) > 0

    def test_low_coverage_answer_is_incorrect(self):
        # Only 1/4 key points matched (coverage 0.25) -> incorrect
        q = _make_question(student_answer="Plants make food using sunlight.")
        evidence = _make_evidence()
        result = evaluate_subjective(q, evidence)
        assert result["correctness"] == "incorrect"
        assert result["awarded_marks"] >= 0

    def test_full_answer_gives_full_or_near_marks(self):
        q = _make_question(
            student_answer="Green plants make food using sunlight, carbon dioxide, water and chlorophyll."
        )
        evidence = _make_evidence()
        result = evaluate_subjective(q, evidence)
        assert result["correctness"] == "correct"
        assert result["awarded_marks"] >= 2.0

    def test_no_evidence_returns_low_confidence(self):
        q = _make_question(student_answer="Plants make food.")
        evidence = {"sources": []}
        result = evaluate_subjective(q, evidence)
        assert result["evaluation_confidence"] <= 0.5
        assert result["correctness"] == "incorrect"

    def test_awarded_marks_do_not_exceed_max(self):
        q = _make_question(
            student_answer="Green plants make food using sunlight, carbon dioxide, water and chlorophyll.",
            max_marks=2,
        )
        evidence = _make_evidence()
        result = evaluate_subjective(q, evidence)
        assert result["awarded_marks"] <= 2

    def test_weak_topic_identified_for_partial_answer(self):
        q = _make_question(student_answer="food")
        evidence = _make_evidence()
        result = evaluate_subjective(q, evidence)
        if result["correctness"] != "correct":
            assert result["weak_topic"] == "Photosynthesis"

    def test_improvement_area_populated_for_missing_points(self):
        q = _make_question(student_answer="food")
        evidence = _make_evidence()
        result = evaluate_subjective(q, evidence)
        if result["missing_key_points"]:
            assert result["improvement_area"] != ""


class TestExtractKeyPoints:
    def test_extracts_from_comma_separated(self):
        evidence = {"sources": [{"content": "sunlight, water, carbon dioxide"}]}
        points = _extract_key_points(evidence)
        assert len(points) == 3

    def test_extracts_from_and_separated(self):
        evidence = {"sources": [{"content": "sunlight and water"}]}
        points = _extract_key_points(evidence)
        assert len(points) == 2

    def test_empty_evidence_returns_empty(self):
        assert _extract_key_points(None) == []
        assert _extract_key_points({"sources": []}) == []

    def test_filters_short_fragments(self):
        evidence = {"sources": [{"content": "sunlight, an, to, water"}]}
        points = _extract_key_points(evidence)
        # Only 'sunlight' and 'water' should survive (len > 2)
        assert all(len(p) > 2 for p in points)


class TestMatchKeyPoints:
    def test_exact_keyword_match(self):
        matched, missing = _match_key_points(
            "sunlight and water", ["sunlight", "water", "carbon dioxide"]
        )
        assert "sunlight" in matched
        assert "water" in matched

    def test_missing_points_reported(self):
        matched, missing = _match_key_points("sunlight", ["sunlight", "chlorophyll"])
        assert "chlorophyll" in missing


class TestBuildComment:
    def test_high_coverage_comment(self):
        comment = _build_comment(["a", "b", "c", "d"], ["e"], 0.8)
        assert "Good answer" in comment

    def test_partial_coverage_comment(self):
        comment = _build_comment(["a", "b"], ["c", "d"], 0.5)
        assert "partially correct" in comment

    def test_zero_coverage_comment(self):
        comment = _build_comment([], ["a", "b"], 0.0)
        assert "does not address" in comment
