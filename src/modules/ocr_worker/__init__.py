"""OCR Worker module - converts uploaded answer sheets into page-wise OCR text."""

from src.modules.ocr_worker.worker import run_ocr
from src.modules.ocr_worker.providers import create_ocr_provider

__all__ = ["run_ocr", "create_ocr_provider"]