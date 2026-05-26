"""Research field-specific writing conventions and best practices."""
from typing import Any

from model_router import llm
from tools.json_utils import extract_json


def get_best_practices(topic: str, domain: str, paper_format: str) -> dict[str, Any]:
    prompt = f"""You are an expert academic writing advisor. Provide comprehensive best practices for writing a research paper.

Topic: {topic}
Domain: {domain}
Paper Format: {paper_format}

Return ONLY valid JSON:
{{
  "abstract_guidelines": "specific guidance for writing the abstract in this field (word count, structure, what to include)",
  "introduction_tips": "how to write a strong introduction in this field",
  "methodology_depth": "level of methodological detail expected",
  "results_presentation": "how results are typically presented (tables, figures, statistics)",
  "citation_density": "typical citations per page for this field",
  "tone": "formal/semi-formal/narrative, and field-specific tone guidance",
  "common_mistakes": ["mistake1", "mistake2", "mistake3"],
  "strong_verbs": ["verb1", "verb2", "verb3", "verb4", "verb5"],
  "section_word_counts": {{
    "abstract": "100-250",
    "introduction": "500-800",
    "methodology": "800-1500",
    "results": "600-1200",
    "discussion": "600-1000",
    "conclusion": "200-400"
  }},
  "ethical_considerations": "IRB/ethics requirements for this domain if any",
  "reproducibility_standards": "what must be included for reproducibility"
}}"""

    raw = llm(prompt, role="fast", max_tokens=2000)
    return extract_json(raw)
