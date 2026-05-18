"""Unit tests for objective evaluator module."""

import pytest
from src.modules.ai_evaluation.objective_evaluator import (
    evaluate_objective,
    _fuzzy_match,
)


def _make_question(**kwargs):
    base = {
        "question_no": "1",
        "question_text": "Sample?",
        "student_answer": "Answer",
        "question_type": "fill_blank",
        "max_marks": 1,
    }
    base.update(kwargs)
    return base


class TestTrueFalse:
    def test_true_answer_exact_match(self):
        evidence = {
            "sources": [{
                "content": "Plants need sunlight to make food.",
                "topic": "Plant Food",
            }]
        }
        q = _make_question(
            question_type="true_false",
            question_text="True or False: Plants need sunlight to make food.",
            student_answer="True",
            max_marks=1,
        )
        result = evaluate_objective(q, evidence)
        assert result["awarded_marks"] == 1
        assert result["correctness"] == "correct"

    def test_false_answer_is_accepted(self):
        q = _make_question(
            question_type="true_false",
            question_text="True or False: The sky is green.",
            student_answer="False",
            max_marks=1,
        )
        result = evaluate_objective(q, None)
        assert result["correctness"] in ("correct", "incorrect")

    def test_blank_true_false(self):
        q = _make_question(
            question_type="true_false",
            student_answer="",
            max_marks=1,
        )
        result = evaluate_objective(q, None)
        assert result["correctness"] == "blank"
        assert result["awarded_marks"] == 0


class TestFillBlank:
    def test_exact_match(self):
        evidence = {"sources": [{"content": "sunlight"}]}
        q = _make_question(
            question_type="fill_blank",
            student_answer="sunlight",
            max_marks=1,
        )
        result = evaluate_objective(q, evidence)
        assert result["awarded_marks"] == 1
        assert result["correctness"] == "correct"

    def test_case_insensitive_match(self):
        evidence = {"sources": [{"content": "Sunlight"}]}
        q = _make_question(
            question_type="fill_blank",
            student_answer="sunlight",
            max_marks=1,
        )
        result = evaluate_objective(q, evidence)
        assert result["correctness"] == "correct"

    def test_blank_answer(self):
        q = _make_question(question_type="fill_blank", student_answer="", max_marks=1)
        result = evaluate_objective(q, None)
        assert result["correctness"] == "blank"
        assert result["awarded_marks"] == 0


class TestFuzzyMatch:
    def test_exact(self):
        assert _fuzzy_match("sunlight", "sunlight") is True

    def test_case_insensitive(self):
        assert _fuzzy_match("Sunlight", "sunlight") is True

    def test_one_char_typo(self):
        assert _fuzzy_match("sunligh", "sunlight") is True

    def test_different_words(self):
        assert _fuzzy_match("water", "sunlight") is False
