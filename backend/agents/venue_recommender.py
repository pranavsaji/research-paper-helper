"""Recommend top journals and conferences for a research topic."""
from typing import Any

from model_router import llm
from tools.json_utils import extract_json


def recommend_venues(topic: str, domain: str, paper_type: str) -> dict[str, Any]:
    prompt = f"""You are an academic publishing expert. Recommend the best publication venues for this research.

Topic: {topic}
Domain: {domain}
Paper Type: {paper_type}

Return ONLY valid JSON:
{{
  "journals": [
    {{
      "name": "Journal full name",
      "abbreviation": "Short name",
      "impact_factor": "approximate IF or range",
      "acceptance_rate": "percentage or range",
      "scope_match": "high|medium|low",
      "open_access": true/false,
      "typical_review_time": "months",
      "submission_url": "publisher URL (not specific paper URL)",
      "why_suitable": "one sentence"
    }}
  ],
  "conferences": [
    {{
      "name": "Conference full name",
      "abbreviation": "Short name",
      "tier": "A*/A/B/C or equivalent",
      "acceptance_rate": "percentage",
      "scope_match": "high|medium|low",
      "typical_deadline": "month range (e.g. February-March)",
      "why_suitable": "one sentence"
    }}
  ],
  "recommendation_rationale": "overall strategy for choosing between journals and conferences",
  "predatory_warning": "any known predatory venues to avoid in this field"
}}

Provide 5 journals and 5 conferences. Focus on reputable, well-known venues."""

    raw = llm(prompt, role="fast", max_tokens=3000)
    return extract_json(raw)
