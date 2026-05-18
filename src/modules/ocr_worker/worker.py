"""OCR worker - converts uploaded answer sheet PDF/images into page-wise OCR output.

Accepts a file path (PDF or image), runs it through the configured OCR provider,
and returns a dict matching the format of fixtures/ocr/sample_ocr_output.json.
"""

import os
import uuid

from src.common.config import load_config
from src.modules.ocr_worker.providers import create_ocr_provider

# File extensions accepted by the worker.
SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp"}


def run_ocr(file_path, job_id=None, config=None):
    """Run OCR on a PDF or image file and return structured page output.

    Args:
        file_path: Absolute or relative path to the uploaded file.
        job_id: Optional job ID.  Generated automatically when omitted.
        config: Optional config dict.  Falls back to project defaults.

    Returns:
        Dict with ``job_id`` and ``pages`` list, where each page has
        ``page_no``, ``ocr_text``, and ``ocr_confidence``.  Compatible
        with the downstream QA-extraction module.

    Raises:
        FileNotFoundError: If *file_path* does not exist.
        ValueError: If the file extension is not supported.
    """
    if config is None:
        config = load_config()

    file_path = os.path.abspath(file_path)

    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. "
            f"Accepted: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if job_id is None:
        job_id = _generate_job_id()

    provider = create_ocr_provider(config)
    pages = provider.process_file(file_path)

    # Flag low-confidence pages using the configured threshold.
    threshold = (
        config.get("confidence_thresholds", {})
        .get("ocr_needs_review_below", 0.6)
    )
    for page in pages:
        page["needs_review"] = page.get("ocr_confidence", 0.0) < threshold

    return {
        "job_id": job_id,
        "pages": pages,
    }


def _generate_job_id():
    """Generate a short unique job identifier."""
    return f"JOB_{uuid.uuid4().hex[:8].upper()}"
