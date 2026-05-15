# PES AI Evaluation Pipeline Structure

This folder contains a clean backend structure for the PES AI Evaluation process.

## Main pipeline

```text
Upload Answer Sheet
→ OCR Worker
→ Q&A + Marks Extraction Worker
→ Marks Validation Worker
→ NCERT Page Index Retrieval Worker
→ AI Evaluation Worker
→ Awarded Marks Validation Worker
→ Report Generation Input JSON
```

## Key rule

Admin will not manually define question-wise marks.

Maximum marks must be extracted from the uploaded question paper / answer sheet.

## First development milestone

Run this flow with dummy data:

```text
Sample Extracted Q&A JSON
→ Marks Validation
→ Dummy NCERT Evidence Retrieval
→ AI Evaluation
→ Awarded Marks Validation
→ Final Evaluation JSON
```

## Main directories

| Folder | Purpose |
|---|---|
| `src/modules/qa_marks_extraction` | Extract questions, answers, question type, and max marks |
| `src/modules/marks_validation` | Validate extracted max marks |
| `src/modules/ncert_retrieval` | Dummy/real RAG retrieval interface |
| `src/modules/ai_evaluation` | Objective and subjective evaluation |
| `src/modules/awarded_marks_validation` | Validate AI-awarded marks |
| `src/modules/report_input` | Build report-ready JSON |
| `src/modules/persistence` | Save jobs, extracted questions, evaluations, and evidence |
| `prompts` | LLM prompts |
| `schemas` | JSON contracts |
| `fixtures` | Dummy data for development/testing |
| `docs` | Process and implementation documentation |
| `tests` | Unit and integration test placeholders |
