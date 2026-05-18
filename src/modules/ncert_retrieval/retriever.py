"""NCERT evidence retrieval interface and dummy implementation."""

import json
import os

from src.common.config import project_root


class NcertRetriever:
    """Base interface for NCERT evidence retrieval."""

    def retrieve(self, question, class_level, subject, language="English"):
        """Retrieve NCERT evidence for a question.

        Args:
            question: Dict with question_no, question_text, question_type.
            class_level: Class/grade level (e.g. 5).
            subject: Subject name (e.g. "Science").
            language: Language of the content.

        Returns:
            Dict with question_no, kb_confidence, and sources list.
        """
        raise NotImplementedError


class DummyNcertRetriever(NcertRetriever):
    """Loads evidence from fixtures/rag/dummy_ncert_evidence.json using keyword matching."""

    def __init__(self, fixture_path=None):
        if fixture_path is None:
            fixture_path = os.path.join(
                project_root(), "fixtures", "rag", "dummy_ncert_evidence.json"
            )
        with open(fixture_path, "r") as f:
            self._evidence_db = json.load(f)

    def retrieve(self, question, class_level, subject, language="English"):
        question_text = question.get("question_text", "").lower()
        question_no = question.get("question_no", "")

        best_match = None
        best_score = 0

        for keyword, evidence in self._evidence_db.items():
            keyword_lower = keyword.lower()
            if keyword_lower in question_text:
                score = len(keyword_lower) / len(question_text) if question_text else 0
                if score > best_score:
                    best_score = score
                    best_match = evidence

        if best_match is not None:
            return {
                "question_no": question_no,
                "kb_confidence": best_match["kb_confidence"],
                "sources": best_match["sources"],
            }

        return {
            "question_no": question_no,
            "kb_confidence": 0.0,
            "sources": [],
        }


def create_retriever(config):
    """Factory function to create the appropriate retriever based on config."""
    if config.get("use_dummy_rag", True):
        return DummyNcertRetriever()
    # Future: return RealNcertRetriever(config["rag_api_url"])
    return DummyNcertRetriever()
