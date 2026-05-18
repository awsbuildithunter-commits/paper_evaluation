"""Unit tests for QA marks extraction module."""

import json
import os
import pytest

from src.modules.qa_marks_extraction.extractor import (
    extract_from_ocr,
    _extract_marks,
    _detect_question_type,
    _split_question_and_answer,
    _parse_page,
)
from src.common.config import project_root


class TestExtractMarks:
    def test_bracket_marks_format(self):
        marks, text, conf = _extract_marks("Q1. What is X? [3 Marks]")
        assert marks == 3
        assert text == "[3 Marks]"
        assert conf == 0.95

    def test_parenthesis_marks_format(self):
        marks, text, conf = _extract_marks("Q1. What is X? (2 Marks)")
        assert marks == 2
        assert conf == 0.95

    def test_single_mark_format(self):
        marks, text, conf = _extract_marks("Q1. Fill blank [1 Mark]")
        assert marks == 1

    def test_bare_bracket_number(self):
        marks, text, conf = _extract_marks("Q1. What is X? [2]")
        assert marks == 2
        assert conf == 0.85

    def test_no_marks_returns_none(self):
        marks, text, conf = _extract_marks("Q1. What is X?")
        assert marks is None
        assert text is None


class TestDetectQuestionType:
    def test_fill_blank_detected(self):
        assert _detect_question_type("Fill in the blank: ____") == "fill_blank"

    def test_true_false_detected(self):
        assert _detect_question_type("True or False: The sky is blue.") == "true_false"

    def test_mcq_detected(self):
        assert _detect_question_type("Choose the correct option: (a) X (b) Y") == "mcq"

    def test_match_following_detected(self):
        assert _detect_question_type("Match the following columns") == "match_following"

    def test_short_question_defaults_to_short_answer(self):
        assert _detect_question_type("What is X?") == "short_answer"

    def test_long_question_defaults_to_long_answer(self):
        long_q = "Explain the detailed process of photosynthesis including the light reactions and dark reactions and how they contribute to the overall energy cycle in plants and their importance in the ecosystem"
        assert _detect_question_type(long_q) == "long_answer"


class TestSplitQuestionAndAnswer:
    def test_answer_colon_format(self):
        raw = "Q1. What is X? [1 Mark]\nAnswer: sunlight"
        question, answer = _split_question_and_answer(raw)
        assert "sunlight" in answer
        assert "Answer" not in question

    def test_no_answer_returns_empty(self):
        raw = "Q1. What is X? [1 Mark]"
        question, answer = _split_question_and_answer(raw)
        assert answer == ""
        assert "What is X" in question


class TestExtractFromOcr:
    def test_extract_from_sample_fixture(self):
        fixture_path = os.path.join(
            project_root(), "fixtures", "ocr", "sample_ocr_output.json"
        )
        with open(fixture_path) as f:
            ocr_data = json.load(f)

        result = extract_from_ocr(ocr_data)

        assert result["job_id"] == "JOB_001"
        assert len(result["questions"]) >= 1

        # Verify first question has expected structure
        q1 = result["questions"][0]
        assert q1["question_no"] == "1"
        assert q1["max_marks"] is not None
        assert q1["question_type"] in [
            "fill_blank", "true_false", "mcq", "short_answer",
            "long_answer", "one_word", "match_following", "diagram", "table", "unknown",
        ]
        assert "ocr_confidence" in q1
        assert "mapping_confidence" in q1

    def test_empty_pages_returns_empty_questions(self):
        result = extract_from_ocr({"job_id": "TEST", "pages": []})
        assert result["questions"] == []

    def test_missing_marks_flags_review(self):
        ocr_data = {
            "job_id": "TEST",
            "pages": [
                {
                    "page_no": 1,
                    "ocr_text": "Q1. What is photosynthesis?\nAnswer: Plants make food.",
                    "ocr_confidence": 0.85,
                }
            ],
        }
        result = extract_from_ocr(ocr_data)
        assert len(result["questions"]) == 1
        q = result["questions"][0]
        assert q["needs_review"] is True
        assert q["max_marks"] is None


class TestParsePage:
    def test_multiple_questions_parsed(self):
        text = (
            "Q1. Fill in the blank: Green plants make food using ____. [1 Mark]\n"
            "Answer: sunlight\n"
            "Q2. What is photosynthesis? [3 Marks]\n"
            "Answer: Plants make food using sunlight."
        )
        questions = _parse_page(text, 1, 0.9)
        assert len(questions) == 2
        assert questions[0]["question_no"] == "1"
        assert questions[1]["question_no"] == "2"
        assert questions[0]["max_marks"] == 1
        assert questions[1]["max_marks"] == 3
