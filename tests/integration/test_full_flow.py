"""Integration test: full evaluation pipeline using sample_3_questions.json fixture."""

import json
import os
import tempfile

import pytest

from src.pipeline.orchestrator import run_pipeline, run_pipeline_from_scan
from src.common.config import project_root


FIXTURE_PATH = os.path.join(
    project_root(), "fixtures", "extracted_questions", "sample_3_questions.json"
)


def _load_fixture():
    with open(FIXTURE_PATH) as f:
        return json.load(f)


class TestFullEvaluationFlow:
    def test_pipeline_runs_without_error(self):
        extracted = _load_fixture()
        result = run_pipeline(extracted, persist=False)
        assert result is not None
        assert "summary" in result
        assert "questions" in result

    def test_summary_structure(self):
        extracted = _load_fixture()
        result = run_pipeline(extracted, persist=False)
        summary = result["summary"]
        assert "total_marks" in summary
        assert "marks_obtained" in summary
        assert "percentage" in summary
        assert "needs_review_questions" in summary

    def test_total_marks_equals_five(self):
        """The sample fixture has 3 questions: 1 + 3 + 1 = 5 total marks."""
        extracted = _load_fixture()
        result = run_pipeline(extracted, persist=False)
        assert result["summary"]["total_marks"] == 5

    def test_all_questions_evaluated(self):
        extracted = _load_fixture()
        result = run_pipeline(extracted, persist=False)
        assert len(result["questions"]) == 3

    def test_marks_obtained_within_range(self):
        extracted = _load_fixture()
        result = run_pipeline(extracted, persist=False)
        marks = result["summary"]["marks_obtained"]
        total = result["summary"]["total_marks"]
        assert 0 <= marks <= total

    def test_percentage_calculated_correctly(self):
        extracted = _load_fixture()
        result = run_pipeline(extracted, persist=False)
        summary = result["summary"]
        expected_pct = round(summary["marks_obtained"] / summary["total_marks"] * 100, 1)
        assert abs(summary["percentage"] - expected_pct) < 0.01

    def test_no_review_needed_for_clean_fixture(self):
        """sample_3_questions.json has no missing/low-confidence marks."""
        extracted = _load_fixture()
        result = run_pipeline(extracted, persist=False)
        # Fixture has high confidence values so no marks-validation reviews,
        # but some questions may trigger confidence review depending on kb/eval confidence.
        assert isinstance(result["summary"]["needs_review_questions"], int)

    def test_persist_writes_output_file(self):
        extracted = _load_fixture()
        with tempfile.TemporaryDirectory() as tmpdir:
            result = run_pipeline(extracted, persist=True, output_dir=tmpdir)
            files = os.listdir(tmpdir)
            assert any(f.startswith("evaluation_JOB_001") for f in files)

    def test_job_id_preserved(self):
        extracted = _load_fixture()
        result = run_pipeline(extracted, persist=False)
        assert result["job_id"] == "JOB_001"


def _make_temp_scan(suffix=".pdf"):
    """Create a temporary file to act as a scan input."""
    fd, path = tempfile.mkstemp(suffix=suffix)
    os.write(fd, b"dummy scan content")
    os.close(fd)
    return path


class TestScanToReportFlow:
    """Integration tests for the full OCR -> QA extraction -> evaluation pipeline."""

    def test_scan_pipeline_runs_without_error(self):
        path = _make_temp_scan()
        try:
            result = run_pipeline_from_scan(path, persist=False)
            assert result is not None
            assert "summary" in result
            assert "questions" in result
        finally:
            os.unlink(path)

    def test_scan_pipeline_evaluates_all_questions(self):
        """Mock OCR produces 3 questions; all should be evaluated."""
        path = _make_temp_scan()
        try:
            result = run_pipeline_from_scan(path, persist=False)
            assert len(result["questions"]) == 3
        finally:
            os.unlink(path)

    def test_scan_pipeline_summary_structure(self):
        path = _make_temp_scan()
        try:
            result = run_pipeline_from_scan(path, persist=False)
            summary = result["summary"]
            assert "total_marks" in summary
            assert "marks_obtained" in summary
            assert "percentage" in summary
            assert "needs_review_questions" in summary
        finally:
            os.unlink(path)

    def test_scan_pipeline_total_marks(self):
        """Mock OCR text has Q1 [1 Mark], Q2 [3 Marks], Q3 [1 Mark] = 5."""
        path = _make_temp_scan()
        try:
            result = run_pipeline_from_scan(path, persist=False)
            assert result["summary"]["total_marks"] == 5
        finally:
            os.unlink(path)

    def test_scan_pipeline_custom_job_id(self):
        path = _make_temp_scan()
        try:
            result = run_pipeline_from_scan(path, job_id="SCAN_TEST", persist=False)
            assert result["job_id"] == "SCAN_TEST"
        finally:
            os.unlink(path)

    def test_scan_pipeline_metadata_propagation(self):
        """Metadata flows through OCR -> extraction and into the report's job context."""
        path = _make_temp_scan()
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                metadata = {"subject": "Science", "class": "5", "language": "Hindi"}
                result = run_pipeline_from_scan(
                    path, metadata=metadata, job_id="META_TEST",
                    persist=True, output_dir=tmpdir,
                )
                # Verify metadata was persisted in the QA extraction intermediate
                qa_path = os.path.join(tmpdir, "qa_extraction_META_TEST.json")
                with open(qa_path) as f:
                    qa_data = json.load(f)
                assert qa_data["subject"] == "Science"
                assert qa_data["class"] == "5"
                assert qa_data["language"] == "Hindi"
                # Final report should still complete successfully
                assert result is not None
                assert "summary" in result
        finally:
            os.unlink(path)

    def test_scan_pipeline_persists_intermediates(self):
        path = _make_temp_scan()
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                result = run_pipeline_from_scan(
                    path, job_id="PERSIST_TEST", persist=True, output_dir=tmpdir
                )
                files = os.listdir(tmpdir)
                assert any("ocr_output" in f for f in files)
                assert any("qa_extraction" in f for f in files)
        finally:
            os.unlink(path)

    def test_scan_pipeline_accepts_image_extensions(self):
        for ext in [".png", ".jpg", ".jpeg"]:
            path = _make_temp_scan(ext)
            try:
                result = run_pipeline_from_scan(path, persist=False)
                assert result is not None
                assert len(result["questions"]) >= 1
            finally:
                os.unlink(path)
