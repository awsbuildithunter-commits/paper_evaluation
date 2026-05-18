"""Unit tests for AI providers, prompt renderer, and schema validation."""

import json
import pytest

from src.modules.ai_evaluation.providers import (
    MockProvider,
    create_provider,
    parse_ai_response,
)
from src.modules.ai_evaluation.prompt_renderer import render_subjective_prompt
from src.common.schema_validator import (
    validate_extracted_questions,
    validate_evaluation_result,
    validate_ncert_retrieval,
)


class TestMockProvider:
    def test_returns_evaluation_dict(self):
        provider = MockProvider()
        result = provider.evaluate("test prompt")
        assert "awarded_marks" in result
        assert "correctness" in result
        assert "evaluation_confidence" in result

    def test_name_is_mock(self):
        assert MockProvider().name == "mock"


class TestCreateProvider:
    def test_default_is_mock(self):
        provider = create_provider()
        assert provider.name == "mock"

    def test_explicit_mock(self):
        provider = create_provider({"ai_provider": "mock"})
        assert provider.name == "mock"

    def test_unknown_provider_falls_back_to_mock(self):
        provider = create_provider({"ai_provider": "nonexistent"})
        assert provider.name == "mock"

    def test_llm_provider_created(self):
        provider = create_provider({
            "ai_provider": "llm",
            "ai_model": "test-model",
        })
        assert "llm" in provider.name


class TestParseAiResponse:
    def test_parses_valid_json(self):
        response = json.dumps({
            "awarded_marks": 2,
            "correctness": "partially_correct",
            "ai_comment": "Good answer.",
            "evaluation_confidence": 0.8,
            "matched_key_points": ["a"],
            "missing_key_points": ["b"],
        })
        result = parse_ai_response(response)
        assert result["awarded_marks"] == 2
        assert result["correctness"] == "partially_correct"

    def test_strips_markdown_fences(self):
        response = '```json\n{"awarded_marks": 1, "correctness": "correct", "ai_comment": "OK", "evaluation_confidence": 0.9}\n```'
        result = parse_ai_response(response)
        assert result["awarded_marks"] == 1

    def test_invalid_json_returns_error(self):
        result = parse_ai_response("not json at all")
        assert result["correctness"] == "incorrect"
        assert result["evaluation_confidence"] == 0.0
        assert "parse error" in result["ai_comment"].lower()

    def test_missing_fields_returns_error(self):
        response = json.dumps({"awarded_marks": 1})
        result = parse_ai_response(response)
        assert "Missing required fields" in result["ai_comment"]


class TestPromptRenderer:
    def test_renders_all_placeholders(self):
        question = {
            "question_text": "What is photosynthesis?",
            "student_answer": "Plants make food.",
            "max_marks": 3,
        }
        evidence = {
            "sources": [
                {
                    "book": "NCERT Science",
                    "chapter": "Plants",
                    "topic": "Photosynthesis",
                    "page_no": 42,
                    "content": "Plants make food using sunlight.",
                }
            ]
        }
        rendered = render_subjective_prompt(question, evidence, 5, "Science")
        assert "What is photosynthesis?" in rendered
        assert "Plants make food." in rendered
        assert "3" in rendered
        assert "Science" in rendered
        assert "NCERT Science" in rendered
        assert "Photosynthesis" in rendered

    def test_empty_evidence_renders_placeholder(self):
        question = {"question_text": "Q", "student_answer": "A", "max_marks": 1}
        rendered = render_subjective_prompt(question, {"sources": []}, 5, "Science")
        assert "No NCERT evidence" in rendered


class TestSchemaValidation:
    def test_valid_extracted_questions(self):
        data = {
            "job_id": "JOB_001",
            "exam_id": "EXAM_001",
            "student_id": "STU_001",
            "class": 5,
            "subject": "Science",
            "questions": [
                {
                    "question_no": "1",
                    "question_text": "Q",
                    "student_answer": "A",
                    "question_type": "short_answer",
                }
            ],
        }
        is_valid, errors = validate_extracted_questions(data)
        assert is_valid is True
        assert errors == []

    def test_invalid_extracted_questions_missing_field(self):
        data = {"job_id": "JOB_001"}  # Missing required fields
        is_valid, errors = validate_extracted_questions(data)
        assert is_valid is False
        assert len(errors) > 0

    def test_valid_evaluation_result(self):
        data = {
            "job_id": "JOB_001",
            "evaluation_status": "completed",
            "questions": [],
            "summary": {
                "total_marks": 5,
                "marks_obtained": 4,
                "percentage": 80,
                "needs_review_questions": 0,
            },
        }
        is_valid, errors = validate_evaluation_result(data)
        assert is_valid is True

    def test_invalid_evaluation_result(self):
        data = {"job_id": "JOB_001"}  # Missing required fields
        is_valid, errors = validate_evaluation_result(data)
        assert is_valid is False

    def test_valid_ncert_retrieval(self):
        data = {
            "question_no": "1",
            "kb_confidence": 0.88,
            "sources": [
                {
                    "kb_chunk_id": "KB_001",
                    "page_id": "PAGE_001",
                    "class": 5,
                    "subject": "Science",
                    "chapter": "Plants",
                    "page_no": 42,
                    "content": "text",
                    "similarity_score": 0.9,
                }
            ],
        }
        is_valid, errors = validate_ncert_retrieval(data)
        assert is_valid is True
