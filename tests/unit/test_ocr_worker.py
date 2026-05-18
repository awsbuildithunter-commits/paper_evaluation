"""Unit tests for OCR worker module."""

import json
import os
import tempfile

import pytest

from src.modules.ocr_worker.providers import (
    MockOCRProvider,
    APIOCRProvider,
    BaseOCRProvider,
    create_ocr_provider,
    _normalize_api_response,
)
from src.modules.ocr_worker.worker import run_ocr, SUPPORTED_EXTENSIONS
from src.common.config import project_root


# ---------------------------------------------------------------------------
# Provider tests
# ---------------------------------------------------------------------------


class TestBaseOCRProvider:
    def test_process_file_raises(self):
        with pytest.raises(NotImplementedError):
            BaseOCRProvider().process_file("/dummy.pdf")

    def test_name_returns_class_name(self):
        assert BaseOCRProvider().name == "BaseOCRProvider"


class TestMockOCRProvider:
    def test_returns_single_page(self):
        provider = MockOCRProvider()
        pages = provider.process_file("/any/path.pdf")
        assert len(pages) == 1
        assert pages[0]["page_no"] == 1
        assert pages[0]["ocr_confidence"] == 0.89

    def test_ocr_text_contains_questions(self):
        pages = MockOCRProvider().process_file("/any/path.pdf")
        text = pages[0]["ocr_text"]
        assert "Q1." in text
        assert "Q2." in text
        assert "Q3." in text

    def test_name_is_mock(self):
        assert MockOCRProvider().name == "mock"


class TestAPIOCRProvider:
    def test_init_stores_config(self):
        provider = APIOCRProvider(
            api_url="https://ocr.example.com/v1",
            api_key_env="MY_KEY",
            timeout=60,
        )
        assert provider.api_url == "https://ocr.example.com/v1"
        assert provider.api_key_env == "MY_KEY"
        assert provider.timeout == 60

    def test_name_is_api(self):
        assert APIOCRProvider().name == "api"

    def test_missing_api_key_raises(self, monkeypatch):
        monkeypatch.delenv("OCR_API_KEY", raising=False)
        provider = APIOCRProvider(api_url="https://ocr.example.com/v1")
        with pytest.raises(RuntimeError, match="OCR API key not found"):
            provider.process_file("/dummy.pdf")

    def test_missing_api_url_raises(self, monkeypatch):
        monkeypatch.setenv("OCR_API_KEY", "test-key")
        provider = APIOCRProvider(api_url="")
        with pytest.raises(RuntimeError, match="OCR API URL is not configured"):
            provider.process_file("/dummy.pdf")

    def test_missing_file_raises(self, monkeypatch):
        monkeypatch.setenv("OCR_API_KEY", "test-key")
        provider = APIOCRProvider(api_url="https://ocr.example.com/v1")
        with pytest.raises(FileNotFoundError):
            provider.process_file("/nonexistent/file.pdf")


class TestCreateOCRProvider:
    def test_default_is_mock(self):
        provider = create_ocr_provider()
        assert provider.name == "mock"

    def test_explicit_mock(self):
        provider = create_ocr_provider({"ocr_provider": "mock"})
        assert provider.name == "mock"

    def test_api_provider_created(self):
        provider = create_ocr_provider({
            "ocr_provider": "api",
            "ocr_api_url": "https://ocr.example.com/v1",
        })
        assert provider.name == "api"
        assert provider.api_url == "https://ocr.example.com/v1"

    def test_unknown_provider_falls_back_to_mock(self):
        provider = create_ocr_provider({"ocr_provider": "unknown"})
        assert provider.name == "mock"


class TestNormalizeAPIResponse:
    def test_standard_pages_key(self):
        data = {
            "pages": [
                {"page_no": 1, "ocr_text": "Hello", "ocr_confidence": 0.95},
                {"page_no": 2, "ocr_text": "World", "ocr_confidence": 0.88},
            ]
        }
        pages = _normalize_api_response(data)
        assert len(pages) == 2
        assert pages[0]["page_no"] == 1
        assert pages[1]["ocr_text"] == "World"

    def test_results_key_fallback(self):
        data = {
            "results": [
                {"page_number": 1, "text": "Page one", "confidence": 0.9}
            ]
        }
        pages = _normalize_api_response(data)
        assert len(pages) == 1
        assert pages[0]["ocr_text"] == "Page one"
        assert pages[0]["ocr_confidence"] == 0.9
        assert pages[0]["page_no"] == 1

    def test_image_url_passthrough(self):
        data = {
            "pages": [
                {
                    "page_no": 1,
                    "ocr_text": "X",
                    "ocr_confidence": 0.9,
                    "image_url": "s3://bucket/page-1.png",
                }
            ]
        }
        pages = _normalize_api_response(data)
        assert pages[0]["image_url"] == "s3://bucket/page-1.png"

    def test_missing_image_url_omitted(self):
        data = {"pages": [{"page_no": 1, "ocr_text": "X", "ocr_confidence": 0.9}]}
        pages = _normalize_api_response(data)
        assert "image_url" not in pages[0]

    def test_empty_response(self):
        assert _normalize_api_response({}) == []


# ---------------------------------------------------------------------------
# Worker tests
# ---------------------------------------------------------------------------


class TestRunOCR:
    def _make_temp_file(self, suffix=".pdf"):
        """Create a temporary file and return its path."""
        fd, path = tempfile.mkstemp(suffix=suffix)
        os.write(fd, b"dummy content")
        os.close(fd)
        return path

    def test_mock_provider_returns_expected_format(self):
        path = self._make_temp_file(".pdf")
        try:
            result = run_ocr(path, job_id="TEST_001")
            assert result["job_id"] == "TEST_001"
            assert "pages" in result
            assert len(result["pages"]) >= 1

            page = result["pages"][0]
            assert "page_no" in page
            assert "ocr_text" in page
            assert "ocr_confidence" in page
        finally:
            os.unlink(path)

    def test_auto_generated_job_id(self):
        path = self._make_temp_file(".png")
        try:
            result = run_ocr(path)
            assert result["job_id"].startswith("JOB_")
            assert len(result["job_id"]) > 4
        finally:
            os.unlink(path)

    def test_file_not_found_raises(self):
        with pytest.raises(FileNotFoundError):
            run_ocr("/nonexistent/path/scan.pdf")

    def test_unsupported_extension_raises(self):
        path = self._make_temp_file(".docx")
        try:
            with pytest.raises(ValueError, match="Unsupported file type"):
                run_ocr(path)
        finally:
            os.unlink(path)

    def test_supported_image_extensions(self):
        for ext in [".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp"]:
            path = self._make_temp_file(ext)
            try:
                result = run_ocr(path, job_id="IMG_TEST")
                assert result["job_id"] == "IMG_TEST"
                assert len(result["pages"]) >= 1
            finally:
                os.unlink(path)

    def test_low_confidence_page_flagged(self):
        """Pages below the OCR confidence threshold get needs_review=True."""
        path = self._make_temp_file(".pdf")
        try:
            # Mock returns 0.89 confidence; set threshold above that
            config = {"ocr_provider": "mock", "confidence_thresholds": {"ocr_needs_review_below": 0.95}}
            result = run_ocr(path, config=config)
            assert result["pages"][0]["needs_review"] is True
        finally:
            os.unlink(path)

    def test_high_confidence_page_not_flagged(self):
        path = self._make_temp_file(".pdf")
        try:
            config = {"ocr_provider": "mock", "confidence_thresholds": {"ocr_needs_review_below": 0.5}}
            result = run_ocr(path, config=config)
            assert result["pages"][0]["needs_review"] is False
        finally:
            os.unlink(path)

    def test_output_compatible_with_qa_extraction(self):
        """Verify the OCR output can be fed into the QA extraction module."""
        from src.modules.qa_marks_extraction.extractor import extract_from_ocr

        path = self._make_temp_file(".pdf")
        try:
            ocr_result = run_ocr(path, job_id="COMPAT_TEST")
            extracted = extract_from_ocr(ocr_result)
            assert extracted["job_id"] == "COMPAT_TEST"
            assert len(extracted["questions"]) >= 1
        finally:
            os.unlink(path)
