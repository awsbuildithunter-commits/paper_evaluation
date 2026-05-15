# Confidence and Review Rules

## Extracted Marks Confidence

| Marks Confidence | Action |
|---|---|
| `>= 0.85` | Use directly |
| `0.70 – 0.84` | Use but flag |
| `< 0.70` | Needs review |
| Missing/null | Needs review |

## Review Thresholds

| Field | Threshold | Action |
|---|---:|---|
| OCR confidence | `< 0.60` | Needs review |
| Mapping confidence | `< 0.70` | Needs review |
| Marks confidence | `< 0.70` | Needs review |
| KB confidence | `< 0.60` | Needs review |
| Evaluation confidence | `< 0.70` | Needs review |

## Overall Confidence Formula

```text
overall_confidence =
  ocr_confidence * 0.30
+ mapping_confidence * 0.25
+ kb_confidence * 0.25
+ evaluation_confidence * 0.20
```

Marks confidence should also be considered separately in review logic.
