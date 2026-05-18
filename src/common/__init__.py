"""Common utilities and configuration."""

from src.common.config import load_config, project_root, CONFIDENCE_WEIGHTS
from src.common.schema_validator import (
    validate_extracted_questions,
    validate_evaluation_result,
    validate_ncert_retrieval,
)

__all__ = [
    "load_config",
    "project_root",
    "CONFIDENCE_WEIGHTS",
    "validate_extracted_questions",
    "validate_evaluation_result",
    "validate_ncert_retrieval",
]