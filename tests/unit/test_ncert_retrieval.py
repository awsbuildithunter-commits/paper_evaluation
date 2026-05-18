"""Unit tests for NCERT retrieval module."""

import pytest
from src.modules.ncert_retrieval.retriever import DummyNcertRetriever, create_retriever


class TestDummyNcertRetriever:
    def setup_method(self):
        self.retriever = DummyNcertRetriever()

    def test_retrieves_evidence_by_keyword(self):
        question = {
            "question_no": "2",
            "question_text": "What is photosynthesis?",
            "question_type": "short_answer",
        }
        result = self.retriever.retrieve(question, 5, "Science")
        assert result["kb_confidence"] > 0
        assert len(result["sources"]) > 0
        assert result["sources"][0]["topic"] == "Photosynthesis"

    def test_no_match_returns_empty_sources(self):
        question = {
            "question_no": "99",
            "question_text": "What is quantum computing?",
            "question_type": "short_answer",
        }
        result = self.retriever.retrieve(question, 5, "Science")
        assert result["kb_confidence"] == 0.0
        assert result["sources"] == []

    def test_returns_correct_question_no(self):
        question = {
            "question_no": "42",
            "question_text": "Plants need sunlight",
            "question_type": "true_false",
        }
        result = self.retriever.retrieve(question, 5, "Science")
        assert result["question_no"] == "42"


class TestCreateRetriever:
    def test_default_creates_dummy(self):
        retriever = create_retriever({"use_dummy_rag": True})
        assert isinstance(retriever, DummyNcertRetriever)

    def test_explicit_dummy(self):
        retriever = create_retriever({"use_dummy_rag": True})
        assert isinstance(retriever, DummyNcertRetriever)
