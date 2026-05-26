"""Generate a field-appropriate paper outline for the selected idea."""
from typing import Any

from model_router import llm
from tools.json_utils import extract_json


def generate_outline(
    idea: dict[str, Any],
    topic_config: dict[str, Any],
    best_practices: dict[str, Any],
    user_notes: str = "",
) -> dict[str, Any]:
    section_structure = topic_config.get("section_structure", [
        "Abstract", "Introduction", "Related Work", "Methodology", "Results", "Discussion", "Conclusion", "References"
    ])
    word_counts = best_practices.get("section_word_counts", {})
    paper_format = topic_config.get("format", "ieee")

    prompt = f"""You are an expert academic author. Create a detailed paper outline.

Research Idea: {idea.get('title')}
Research Question: {idea.get('research_question')}
Hypothesis: {idea.get('hypothesis')}
Methodology Sketch: {idea.get('methodology_sketch')}
Paper Format: {paper_format}
Section Structure: {section_structure}
User Notes: {user_notes if user_notes else 'None'}

Create a detailed outline. Return ONLY valid JSON:
{{
  "paper_title": "full proposed paper title (informative, not clickbait)",
  "running_title": "short title for header (max 50 chars)",
  "sections": [
    {{
      "name": "section name",
      "order": 1,
      "target_words": 300,
      "subsections": ["Subsection 1", "Subsection 2"],
      "key_points": ["point to make", "argument to develop", "result to show"],
      "figures_tables": ["Figure 1: ...", "Table 1: ..."],
      "citations_needed": "approximate number of citations"
    }}
  ],
  "abstract_keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"],
  "total_estimated_words": 6000,
  "contributions_list": ["contribution1", "contribution2", "contribution3"]
}}"""

    raw = llm(prompt, role="fast", max_tokens=3000)
    return extract_json(raw)
