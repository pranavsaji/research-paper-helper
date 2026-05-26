"""Generate novel research ideas from synthesis + user context."""
import json
from typing import Any

from model_router import llm
from tools.json_utils import extract_json
from tools.vector_store import search_papers


def generate_ideas(
    topic: str,
    synthesis: dict[str, Any],
    best_practices: dict[str, Any],
    session_id: str,
) -> list[dict[str, Any]]:
    gaps = synthesis.get("research_gaps", [])
    open_problems = synthesis.get("open_problems", [])
    methods = synthesis.get("dominant_methods", [])

    context_papers = search_papers(session_id, topic, n_results=8)
    context_str = "\n".join(
        f"- {p.get('title', '')} ({p.get('year', '')}): {p.get('snippet', '')[:200]}"
        for p in context_papers
    )

    prompt = f"""You are a creative and rigorous research advisor. Generate 5 novel, publishable research ideas.

Topic: {topic}

Research Gaps Identified:
{json.dumps(gaps, indent=2)}

Open Problems:
{json.dumps(open_problems, indent=2)}

Dominant Methods in Field: {', '.join(methods)}

Related Papers Context:
{context_str}

For each idea, assess novelty by checking how much it overlaps with existing work.

Return ONLY valid JSON — a list of 5 idea objects:
[
  {{
    "id": 1,
    "title": "concise idea title",
    "research_question": "the specific research question this idea answers",
    "hypothesis": "testable hypothesis",
    "novelty_score": 0.0-1.0,
    "novelty_explanation": "why this hasn't been done / what's new",
    "methodology_sketch": "2-3 sentences on how to approach this",
    "expected_contribution": "what the field gains",
    "feasibility": "high|medium|low",
    "estimated_timeline": "e.g. 6-12 months",
    "target_venue_type": "top conference|journal|workshop",
    "addresses_gap": "which gap from above this addresses",
    "risks": ["risk1", "risk2"],
    "required_resources": ["resource1", "resource2"]
  }}
]

Make ideas genuinely novel, specific, and actionable. Vary difficulty and approach."""

    raw = llm(prompt, role="quality", max_tokens=5000)
    return extract_json(raw)
