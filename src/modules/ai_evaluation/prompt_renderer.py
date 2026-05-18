"""Render evaluation prompts from templates with question/evidence data."""

import os

from src.common.config import project_root


def render_subjective_prompt(question, evidence, class_level, subject, template_path=None):
    """Render the subjective evaluation prompt with question data.

    Args:
        question: Dict with question_text, student_answer, max_marks.
        evidence: Dict with sources list (NCERT evidence).
        class_level: Class/grade level.
        subject: Subject name.
        template_path: Optional path to prompt template file.

    Returns:
        Fully rendered prompt string ready to send to an LLM.
    """
    if template_path is None:
        template_path = os.path.join(
            project_root(), "prompts", "subjective_evaluation_prompt.txt"
        )

    template = _load_template(template_path)

    # Format NCERT evidence as readable text
    evidence_text = _format_evidence(evidence)

    rendered = template.replace("{{question_text}}", question.get("question_text", ""))
    rendered = rendered.replace("{{student_answer}}", question.get("student_answer", ""))
    rendered = rendered.replace("{{class}}", str(class_level))
    rendered = rendered.replace("{{subject}}", str(subject))
    rendered = rendered.replace("{{max_marks}}", str(question.get("max_marks", 0)))
    rendered = rendered.replace("{{ncert_evidence}}", evidence_text)

    return rendered


def _load_template(template_path):
    """Load a prompt template from disk."""
    with open(template_path, "r") as f:
        return f.read()


def _format_evidence(evidence):
    """Format NCERT evidence sources into readable text for the prompt."""
    if not evidence or not evidence.get("sources"):
        return "No NCERT evidence available for this question."

    parts = []
    for i, source in enumerate(evidence["sources"], 1):
        lines = [
            f"Source {i}:",
            f"  Book: {source.get('book', 'N/A')}",
            f"  Chapter: {source.get('chapter', 'N/A')}",
            f"  Topic: {source.get('topic', 'N/A')}",
            f"  Page: {source.get('page_no', 'N/A')}",
            f"  Content: {source.get('content', 'N/A')}",
        ]
        parts.append("\n".join(lines))

    return "\n\n".join(parts)
