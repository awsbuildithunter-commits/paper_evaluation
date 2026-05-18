"""Validate data dicts against the project JSON schemas."""

import json
import os

from jsonschema import validate, ValidationError

from src.common.config import project_root

_SCHEMA_DIR = os.path.join(project_root(), "schemas")

_SCHEMA_CACHE = {}


def validate_data(data, schema_name):
    """Validate a data dict against a named JSON schema.

    Args:
        data: The dict to validate.
        schema_name: Schema filename (e.g. 'extracted_questions.schema.json').

    Returns:
        Tuple of (is_valid: bool, errors: list[str]).
    """
    schema = _load_schema(schema_name)
    try:
        validate(instance=data, schema=schema)
        return True, []
    except ValidationError as e:
        return False, [e.message]


def validate_extracted_questions(data):
    """Validate data against the extracted_questions schema."""
    return validate_data(data, "extracted_questions.schema.json")


def validate_evaluation_result(data):
    """Validate data against the evaluation_result schema."""
    return validate_data(data, "evaluation_result.schema.json")


def validate_ncert_retrieval(data):
    """Validate data against the ncert_retrieval schema."""
    return validate_data(data, "ncert_retrieval.schema.json")


def _load_schema(schema_name):
    """Load and cache a JSON schema by filename."""
    if schema_name not in _SCHEMA_CACHE:
        schema_path = os.path.join(_SCHEMA_DIR, schema_name)
        with open(schema_path, "r") as f:
            _SCHEMA_CACHE[schema_name] = json.load(f)
    return _SCHEMA_CACHE[schema_name]
