# Database Tables

## evaluation_jobs

```text
id
job_id
exam_id
student_id
status
started_at
completed_at
retry_count
error_message
created_at
updated_at
```

## extracted_questions

```text
id
job_id
exam_id
student_id
question_no
question_text
student_answer
question_type
page_no
max_marks
marks_text_detected
marks_confidence
marks_source
ocr_confidence
mapping_confidence
needs_review
review_reason
raw_extraction_json
created_at
updated_at
```

## question_evaluations

```text
id
evaluation_job_id
job_id
exam_id
student_id
question_no
question_text
student_answer
question_type
max_marks
awarded_marks
correctness
matched_key_points
missing_key_points
ai_comment
improvement_area
weak_topic
ocr_confidence
mapping_confidence
marks_confidence
kb_confidence
evaluation_confidence
overall_confidence
needs_review
review_reason
validation_status
raw_ai_response
created_at
updated_at
```

## evaluation_evidence

```text
id
question_evaluation_id
kb_chunk_id
page_id
class
subject
book
chapter
topic
page_no
content_snippet
similarity_score
created_at
```
