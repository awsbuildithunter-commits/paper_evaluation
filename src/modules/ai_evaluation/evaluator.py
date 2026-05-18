"""Main evaluation router - delegates to objective or subjective evaluators."""

from src.modules.ai_evaluation.objective_evaluator import is_objective, evaluate_objective
from src.modules.ai_evaluation.subjective_evaluator import is_subjective, evaluate_subjective


def evaluate_question(question, evidence, config=None):
    """Evaluate a single question by routing to the appropriate evaluator."""
    question_type = question.get("question_type", "unknown")

    if is_objective(question_type):
        result = evaluate_objective(question, evidence)
    else:
        result = evaluate_subjective(question, evidence, config)

    result["question_no"] = question.get("question_no")
    result["question_text"] = question.get("question_text")
    result["student_answer"] = question.get("student_answer")
    result["question_type"] = question_type
    result["max_marks"] = question.get("max_marks")

    return result


def evaluate_all(questions, evidence_map, config=None):
    """Evaluate all questions.

    Args:
        questions: List of question dicts.
        evidence_map: Dict mapping question_no to NCERT evidence.
        config: Optional config dict.

    Returns:
        List of evaluation result dicts.
    """
    results = []
    for question in questions:
        q_no = question.get("question_no", "")
        evidence = evidence_map.get(
            q_no, {"question_no": q_no, "kb_confidence": 0.0, "sources": []}
        )
        result = evaluate_question(question, evidence, config)
        results.append(result)
    return results
