# Integration Test: Full Evaluation Flow

Input fixture:

```text
fixtures/extracted_questions/sample_3_questions.json
```

Expected flow:

```text
Marks Validation
→ Dummy NCERT Retrieval
→ Evaluation
→ Awarded Marks Validation
→ Final Evaluation JSON
```

Expected summary:

```json
{
  "total_marks": 5,
  "marks_obtained": 4,
  "percentage": 80,
  "needs_review_questions": 0
}
```
