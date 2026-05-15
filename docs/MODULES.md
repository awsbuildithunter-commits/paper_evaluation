# Module Breakdown

## Module 1: OCR Worker

Folder:

```text
src/modules/ocr_worker
```

Purpose:

- receive uploaded answer sheet
- convert PDF/images into page-wise OCR text
- store page images and OCR confidence

Output:

```json
{
  "job_id": "JOB_001",
  "pages": []
}
```

---

## Module 2: Q&A + Marks Extraction Worker

Folder:

```text
src/modules/qa_marks_extraction
```

Purpose:

- extract question-answer pairs
- extract maximum marks from the printed paper
- detect question type
- return structured JSON
- never evaluate answers

Supported question types:

```text
fill_blank
one_word
true_false
mcq
match_following
short_answer
long_answer
diagram
table
unknown
```

Supported marks formats:

```text
[1 Mark]
[2 Marks]
(3 Marks)
3M
3 m
Marks: 5
Q1. ... [2]
Q1. ... (2)
1 × 5 = 5
Answer any 2, 3 marks each
Section A: 10 marks
```

---

## Module 3: Marks Validation Worker

Folder:

```text
src/modules/marks_validation
```

Purpose:

- validate extracted max marks
- calculate total extracted marks
- compare with expected total marks, if available
- flag low-confidence marks

Confidence policy:

| Marks Confidence | Action |
|---|---|
| `>= 0.85` | Use directly |
| `0.70 – 0.84` | Use but flag |
| `< 0.70` | Needs review |
| Missing/null | Needs review |

---

## Module 4: NCERT Page Index Retrieval Worker

Folder:

```text
src/modules/ncert_retrieval
```

Purpose:

- expose replaceable RAG retrieval interface
- use dummy fixture data now
- call real RAG API later

Important:

Do not hardcode NCERT evidence inside the AI evaluator.

---

## Module 5: AI Evaluation Worker

Folder:

```text
src/modules/ai_evaluation
```

Purpose:

- route each question by type
- evaluate objective questions with code
- evaluate subjective questions with AI and NCERT evidence
- generate marks, comments, weak topics, and improvement areas

---

## Module 6: Awarded Marks Validation Worker

Folder:

```text
src/modules/awarded_marks_validation
```

Purpose:

- validate AI output
- ensure `awarded_marks <= max_marks`
- calculate confidence
- flag review cases

---

## Module 7: Persistence

Folder:

```text
src/modules/persistence
```

Purpose:

Save:

- evaluation jobs
- extracted questions
- question evaluations
- evaluation evidence

---

## Module 8: Report Input Builder

Folder:

```text
src/modules/report_input
```

Purpose:

- convert validated evaluation result into final report-ready JSON
