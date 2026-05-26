"""Apply user feedback to regenerate specific sections."""
from typing import Any, Generator

from model_router import stream_llm


def apply_feedback(
    section_name: str,
    original_content: str,
    user_feedback: str,
    outline: dict[str, Any],
    topic_config: dict[str, Any],
    idea: dict[str, Any],
) -> Generator[str, None, str]:
    """Stream a revised section incorporating user feedback."""
    paper_title = outline.get("paper_title", "")
    citation_style = topic_config.get("citation_style", "IEEE")

    prompt = f"""You are revising a section of an academic paper based on author feedback.

Paper: {paper_title}
Section: {section_name}
Citation Style: {citation_style}

Original Section:
---
{original_content}
---

Author Feedback:
{user_feedback}

Revise the section to fully address the feedback while:
- Maintaining academic tone and {citation_style} citation style
- Preserving what was already good
- Making targeted, precise changes that directly address the feedback
- Not changing content unrelated to the feedback

Return only the revised section text, no preamble or explanation."""

    yield from stream_llm(prompt, role="quality", max_tokens=2000)


def compute_diff(original: str, revised: str) -> list[dict[str, Any]]:
    """Return a simple line-level diff for the frontend diff view."""
    orig_lines = original.splitlines()
    rev_lines = revised.splitlines()

    import difflib
    differ = difflib.unified_diff(orig_lines, rev_lines, lineterm="", n=2)
    changes = []
    for line in differ:
        if line.startswith("+++") or line.startswith("---") or line.startswith("@@"):
            continue
        if line.startswith("+"):
            changes.append({"type": "add", "text": line[1:]})
        elif line.startswith("-"):
            changes.append({"type": "remove", "text": line[1:]})
        else:
            changes.append({"type": "context", "text": line[1:]})

    return changes
