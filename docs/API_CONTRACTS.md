# API Contracts

## Start Evaluation

```http
POST /api/evaluations/start
```

Request:

```json
{
  "job_id": "JOB_001"
}
```

Response:

```json
{
  "status": "queued",
  "job_id": "JOB_001"
}
```

---

## Get Evaluation Status

```http
GET /api/evaluations/{job_id}/status
```

Response:

```json
{
  "job_id": "JOB_001",
  "status": "Evaluation Completed",
  "total_questions": 10,
  "evaluated_questions": 10,
  "needs_review_questions": 1
}
```

---

## Get Evaluation Result

```http
GET /api/evaluations/{job_id}/result
```

Response:

```json
{
  "job_id": "JOB_001",
  "marks_obtained": 15,
  "total_marks": 20,
  "percentage": 75,
  "questions": []
}
```

---

## RAG Retrieval Contract

Request:

```json
{
  "class": 5,
  "subject": "Science",
  "language": "English",
  "question_no": "1",
  "question_text": "What is photosynthesis?",
  "question_type": "short_answer"
}
```

Response:

```json
{
  "question_no": "1",
  "kb_confidence": 0.88,
  "sources": [
    {
      "kb_chunk_id": "KB_001",
      "page_id": "NCERT_C5_SCI_CH03_P42",
      "class": 5,
      "subject": "Science",
      "book": "NCERT Science",
      "chapter": "Plants",
      "topic": "Photosynthesis",
      "page_no": 42,
      "content": "Green plants make food using sunlight, carbon dioxide, water and chlorophyll.",
      "similarity_score": 0.91
    }
  ]
}
```
