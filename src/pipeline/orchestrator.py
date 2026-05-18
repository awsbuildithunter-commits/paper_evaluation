"""Pipeline orchestrator - chains all evaluation modules in sequence."""

import json
import os

from src.common.config import load_config
from src.modules.ocr_worker.worker import run_ocr
from src.modules.qa_marks_extraction.extractor import extract_from_ocr
from src.modules.marks_validation.validator import validate_marks
from src.modules.ncert_retrieval.retriever import create_retriever
from src.modules.ai_evaluation.evaluator import evaluate_all
from src.modules.awarded_marks_validation.validator import validate_awarded_marks
from src.modules.report_input.builder import build_report_input
from src.modules.persistence.store import save_result, save_intermediate


def run_pipeline(extracted_data, config=None, persist=True, output_dir=None):
    """Run the full evaluation pipeline.

    Flow:
        load extracted questions
        -> validate marks
        -> retrieve NCERT evidence
        -> evaluate answers
        -> validate awarded marks
        -> build report input
        -> persist result

    Args:
        extracted_data: Dict conforming to schemas/extracted_questions.schema.json.
        config: Optional config dict.
        persist: Whether to save result and intermediates to disk.
        output_dir: Optional override for output directory.

    Returns:
        Final report-ready dict.
    """
    if config is None:
        config = load_config()

    job_id = extracted_data.get("job_id", "unknown")
    class_level = extracted_data.get("class", "")
    subject = extracted_data.get("subject", "")
    language = extracted_data.get("language", "English")

    # Step 1: Validate marks
    marks_validated = validate_marks(extracted_data, config)
    if persist:
        save_intermediate(marks_validated, "marks_validation", job_id, output_dir)

    # Use validated questions going forward
    validated_questions = marks_validated["questions"]

    # Step 2: Retrieve NCERT evidence for each question
    retriever = create_retriever(config)
    evidence_map = {}
    for question in validated_questions:
        evidence = retriever.retrieve(question, class_level, subject, language)
        evidence_map[question["question_no"]] = evidence

    if persist:
        save_intermediate(evidence_map, "ncert_evidence", job_id, output_dir)

    # Step 3: Evaluate answers
    # Use a copy of extracted_data with validated questions
    validated_extracted = dict(extracted_data)
    validated_extracted["questions"] = validated_questions

    evaluation_results = evaluate_all(validated_questions, evidence_map, config)

    # Attach kb_confidence from evidence to each result
    for result in evaluation_results:
        q_no = result.get("question_no", "")
        if q_no in evidence_map:
            result["kb_confidence"] = evidence_map[q_no].get("kb_confidence", 0.0)

    if persist:
        save_intermediate(evaluation_results, "evaluation_results", job_id, output_dir)

    # Step 4: Validate awarded marks
    awarded_validated = validate_awarded_marks(
        evaluation_results, validated_extracted, config
    )
    if persist:
        save_intermediate(awarded_validated, "awarded_marks_validation", job_id, output_dir)

    # Step 5: Build report input
    report = build_report_input(awarded_validated, extracted_data)

    # Step 6: Persist final result
    if persist:
        save_result(report, output_dir)

    return report


def run_pipeline_from_file(fixture_path, config=None, persist=True, output_dir=None):
    """Load extracted questions from a JSON file and run the pipeline.

    Args:
        fixture_path: Path to a JSON file matching extracted_questions.schema.json.
        config: Optional config dict.
        persist: Whether to save outputs to disk.
        output_dir: Optional output directory override.

    Returns:
        Final report-ready dict.
    """
    with open(fixture_path, "r") as f:
        extracted_data = json.load(f)
    return run_pipeline(extracted_data, config, persist, output_dir)


def run_pipeline_from_scan(file_path, metadata=None, job_id=None,
                           config=None, persist=True, output_dir=None):
    """Run the full pipeline starting from a raw PDF or image file.

    Flow:
        OCR scan
        -> extract question-answer pairs
        -> validate marks
        -> retrieve NCERT evidence
        -> evaluate answers
        -> validate awarded marks
        -> build report input
        -> persist result

    Args:
        file_path: Path to a PDF or image answer sheet.
        metadata: Optional dict with exam-level fields (exam_id, student_id,
            class, subject, language) to attach to the extracted data.
            These override any values the OCR/extraction steps produce.
        job_id: Optional job ID.  Auto-generated when omitted.
        config: Optional config dict.
        persist: Whether to save result and intermediates to disk.
        output_dir: Optional override for output directory.

    Returns:
        Final report-ready dict.
    """
    if config is None:
        config = load_config()

    # Step 0a: OCR
    ocr_data = run_ocr(file_path, job_id=job_id, config=config)
    effective_job_id = ocr_data["job_id"]

    if persist:
        save_intermediate(ocr_data, "ocr_output", effective_job_id, output_dir)

    # Attach exam-level metadata so downstream extraction can propagate it.
    if metadata:
        ocr_data.update(metadata)

    # Step 0b: Extract question-answer pairs from OCR output
    extracted_data = extract_from_ocr(ocr_data, config=config)

    if persist:
        save_intermediate(extracted_data, "qa_extraction", effective_job_id, output_dir)

    # Continue with the standard evaluation pipeline
    return run_pipeline(extracted_data, config, persist, output_dir)
