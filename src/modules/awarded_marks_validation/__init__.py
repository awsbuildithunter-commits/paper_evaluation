"""Awarded Marks Validation Worker."""

from src.modules.awarded_marks_validation.validator import (
    validate_awarded_marks,
    calculate_overall_confidence,
)

__all__ = ["validate_awarded_marks", "calculate_overall_confidence"]