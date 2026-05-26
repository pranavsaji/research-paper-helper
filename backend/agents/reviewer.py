"""Internal quality review — debate with writer agent before finalizing."""
import json
from typing import Any

from model_router import llm
from tools.json_utils import extract_json


def review_section(
    section_name: str,
    section_content: str,
    outline: dict[str, Any],
    topic_config: dict[str, Any],
    round_num: int = 1,
) -> dict[str, Any]:
    """Returns a review dict with score, issues, and revised content if needed."""
    citation_style = topic_config.get("citation_style", "IEEE")
    paper_format = topic_config.get("format", "ieee")

    prompt = f"""You are a rigorous peer reviewer for a {paper_format.upper()} format paper.

Section: {section_name}
Citation Style: {citation_style}
Review Round: {round_num}

Content to Review:
---
{section_content[:3000]}
---

Evaluate and return ONLY valid JSON:
{{
  "quality_score": 0-10,
  "coherence": 0-10,
  "citation_quality": 0-10,
  "argument_strength": 0-10,
  "issues": [
    {{"type": "critical|major|minor", "description": "specific issue", "location": "paragraph/sentence hint"}}
  ],
  "suggestions": ["suggestion1", "suggestion2"],
  "figure_table_suggestions": ["where a figure would help", "where a table would help"],
  "plagiarism_risk": "low|medium|high",
  "needs_revision": true/false,
  "revision_priority": "critical|important|optional"
}}"""

    raw = llm(prompt, role="fast", max_tokens=2000)
    return extract_json(raw)


def revise_section_with_review(
    section_content: str,
    review: dict[str, Any],
    section_name: str,
    topic_config: dict[str, Any],
) -> str:
    """Apply reviewer feedback to improve a section."""
    issues = review.get("issues", [])
    critical = [i for i in issues if i.get("type") == "critical"]
    major = [i for i in issues if i.get("type") == "major"]

    if not critical and not major:
        return section_content

    prompt = f"""Revise this {section_name} section to address peer review feedback.

Original Content:
---
{section_content[:3000]}
---

Critical Issues to Fix:
{json.dumps(critical, indent=2)}

Major Issues to Fix:
{json.dumps(major, indent=2)}

Reviewer Suggestions:
{json.dumps(review.get('suggestions', []), indent=2)}

Rewrite the section addressing all critical and major issues. Preserve the good parts.
Return ONLY the revised section text, no preamble."""

    return llm(prompt, role="quality", max_tokens=2000)
