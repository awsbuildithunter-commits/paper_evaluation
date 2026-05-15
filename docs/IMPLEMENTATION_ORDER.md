# Recommended Implementation Order

## Step 1: Inspect existing project

Before editing code, detect:

1. backend framework
2. language/runtime
3. queue/job system
4. database models/migrations
5. OCR or AI modules
6. environment/config pattern

## Step 2: Create module folders

Create or map these modules:

```text
qa_marks_extraction
marks_validation
ncert_retrieval
ai_evaluation
awarded_marks_validation
report_input
persistence
```

## Step 3: Implement schemas/types

Create types for:

- extracted question
- marks validation result
- RAG evidence
- evaluation result
- report input

## Step 4: Implement validation functions

Start with pure functions:

- validate extracted max marks
- validate awarded marks
- calculate confidence
- create review flags

## Step 5: Implement objective evaluators

Support:

- fill_blank
- one_word
- true_false
- mcq
- match_following

## Step 6: Implement dummy NCERT retrieval

Use fixture:

```text
fixtures/rag/dummy_ncert_evidence.json
```

## Step 7: Implement subjective AI evaluator

Use provider abstraction.

Do not hardcode API keys.

## Step 8: Implement orchestrator

Flow:

```text
load extracted questions
→ validate marks
→ retrieve NCERT evidence
→ evaluate answers
→ validate awarded marks
→ build report input
```

## Step 9: Add persistence

Save:

- raw extraction
- raw AI response
- evidence references
- final result

## Step 10: Add tests

Add unit and integration tests.

## Step 11: Connect real RAG later

Replace dummy retrieval with real RAG API when ready.
