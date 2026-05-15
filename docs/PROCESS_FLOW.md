# PES AI Evaluation Process Flow

## 1. Upload Answer Sheet

Teacher uploads a completed physical answer sheet.

The uploaded file contains:

- printed questions
- student handwritten or typed answers
- question-wise maximum marks printed on paper

## 2. OCR Worker

Reads uploaded PDF/image and returns page-wise OCR data.

Output example:

```json
{
  "job_id": "JOB_001",
  "pages": [
    {
      "page_no": 1,
      "ocr_text": "Q1. What is photosynthesis? [3 Marks] ...",
      "ocr_confidence": 0.86,
      "image_url": "s3://bucket/page-1.png"
    }
  ]
}
```

## 3. Q&A + Marks Extraction Worker

Converts OCR/page data into structured question records.

Extracts:

- question number
- question text
- student answer
- question type
- max marks
- detected marks text
- confidence values

This worker must not evaluate answers.

## 4. Marks Validation Worker

Validates the extracted max marks before evaluation.

It checks:

- marks exist
- marks are numeric
- marks are greater than 0
- marks confidence is acceptable
- total extracted marks match expected total marks, if available

## 5. NCERT Page Index Retrieval Worker

Fetches NCERT evidence for each question.

For now:

```text
Evaluation Worker → Dummy NCERT Retrieval Service → Static fixture data
```

Later:

```text
Evaluation Worker → Real RAG/Page Index API → Actual NCERT evidence
```

## 6. AI Evaluation Worker

Evaluates answers.

Rules:

- objective questions use rule-based scoring
- subjective questions use AI + NCERT evidence
- AI cannot award marks above extracted max marks

## 7. Awarded Marks Validation Worker

Validates AI output with code.

Checks:

- awarded marks are numeric
- awarded marks are not negative
- awarded marks do not exceed max marks
- low confidence questions are flagged

## 8. Report Input Builder

Builds final report-ready JSON.

This output can be passed to the Report Generation module.
