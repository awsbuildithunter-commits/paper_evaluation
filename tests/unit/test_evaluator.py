"""Unit tests for the evaluation router (evaluator.py)."""

import pytest
from src.modules.ai_evaluation.evaluator import evaluate_question, evaluate_all


def _make_question(**kwargs):
    base = {
        "question_no": "1",
        "question_text": "Fill in the blank: Plants make food using ____.",
        "student_answer": "sunlight",
        "question_type": "fill_blank",
        "max_marks": 1,
    }
    base.update(kwargs)
    return base


class TestEvaluateQuestion:
    def test_routes_objective_to_objective_evaluator(self):
        q = _make_question(question_type="fill_blank", student_answer="sunlight")
        evidence = {"sources": [{"content": "sunlight"}]}
        result = evaluate_question(q, evidence)
        assert result["correctness"] == "correct"
        assert result["question_type"] == "fill_blank"

    def test_routes_subjective_to_subjective_evaluator(self):
        q = _make_question(
            question_type="short_answer",
            question_text="What is photosynthesis?",
            student_answer="Plants make food using sunlight.",
            max_marks=3,
        )
        evidence = {
            "sources": [{"content": "Green plants make food using sunlight, carbon dioxide, water and chlorophyll.", "topic": "Photosynthesis"}]
        }
        result = evaluate_question(q, evidence)
        assert result["question_type"] == "short_answer"
        assert "awarded_marks" in result

    def test_preserves_question_metadata(self):
        q = _make_question(question_no="5", question_text="Test Q")
        result = evaluate_question(q, {"sources": []})
        assert result["question_no"] == "5"
        assert result["question_text"] == "Test Q"

    def test_blank_answer_gives_zero(self):
        q = _make_question(student_answer="", question_type="true_false")
        result = evaluate_question(q, None)
        assert result["awarded_marks"] == 0
        assert result["correctness"] == "blank"


class TestEvaluateAll:
    def test_evaluates_all_questions(self):
        questions = [
            _make_question(question_no="1", question_type="fill_blank"),
            _make_question(question_no="2", question_type="true_false", student_answer="True",
                           question_text="True or False: The sky is blue."),
        ]
        evidence_map = {
            "1": {"sources": [{"content": "sunlight"}]},
            "2": {"sources": []},
        }
        results = evaluate_all(questions, evidence_map)
        assert len(results) == 2
        assert results[0]["question_no"] == "1"
        assert results[1]["question_no"] == "2"

    def test_missing_evidence_uses_default(self):
        questions = [_make_question(question_no="99")]
        results = evaluate_all(questions, {})
        assert len(results) == 1
        # Should still produce a result even without evidence
        assert "awarded_marks" in results[0]
