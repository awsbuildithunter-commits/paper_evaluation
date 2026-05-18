"""Load evaluation configuration."""

import json
import os

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

DEFAULT_CONFIG = {
    "use_dummy_rag": True,
    "rag_api_url": "",
    "ai_provider": "mock",
    "ai_model": "replace-with-model-name",
    "max_ai_retries": 2,
    "ocr_provider": "mock",
    "ocr_api_url": "",
    "ocr_api_key_env": "OCR_API_KEY",
    "ocr_timeout": 120,
    "confidence_thresholds": {
        "ocr_needs_review_below": 0.6,
        "mapping_needs_review_below": 0.7,
        "marks_needs_review_below": 0.7,
        "marks_flag_below": 0.85,
        "kb_needs_review_below": 0.6,
        "evaluation_needs_review_below": 0.7,
    },
    "scoring_weights": {
        "factual_correctness": 0.4,
        "key_concept_coverage": 0.3,
        "relevance": 0.15,
        "completeness": 0.1,
        "language_spelling_tolerance": 0.05,
    },
}

# Overall confidence formula weights from docs/CONFIDENCE_RULES.md
CONFIDENCE_WEIGHTS = {
    "ocr_confidence": 0.30,
    "mapping_confidence": 0.25,
    "kb_confidence": 0.25,
    "evaluation_confidence": 0.20,
}


def load_config(config_path=None):
    """Load config from file, falling back to defaults."""
    if config_path is None:
        config_path = os.path.join(_PROJECT_ROOT, "config", "evaluation.config.example.json")

    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            user_config = json.load(f)
        merged = {**DEFAULT_CONFIG, **user_config}
        if "confidence_thresholds" in user_config:
            merged["confidence_thresholds"] = {
                **DEFAULT_CONFIG["confidence_thresholds"],
                **user_config["confidence_thresholds"],
            }
        if "scoring_weights" in user_config:
            merged["scoring_weights"] = {
                **DEFAULT_CONFIG["scoring_weights"],
                **user_config["scoring_weights"],
            }
        return merged

    return dict(DEFAULT_CONFIG)


def project_root():
    """Return the project root directory path."""
    return _PROJECT_ROOT
