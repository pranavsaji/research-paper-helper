"""Synthesize discovered papers, extract contributions, identify research gaps."""
from typing import Any

from model_router import llm
from tools.json_utils import extract_json
from tools.vector_store import search_papers


def synthesize_literature(session_id: str, topic: str, papers: list[dict[str, Any]]) -> dict[str, Any]:
    top_papers = papers[:25]
    paper_summaries = "\n".join(
        f"[{i+1}] {p.get('title', '')} ({p.get('year', '')}) — {(p.get('abstract', '') or '')[:200]}"
        for i, p in enumerate(top_papers)
    )

    prompt = f"""You are a senior researcher synthesizing the literature on: "{topic}"

Here are the top relevant papers found:

{paper_summaries}

Analyze these papers and return a comprehensive synthesis. Return ONLY valid JSON:
{{
  "key_themes": [
    {{"theme": "theme name", "description": "2-3 sentences", "paper_indices": [1, 2, 3]}}
  ],
  "major_contributions": [
    {{"contribution": "what was contributed", "papers": ["paper title"], "year_range": "e.g. 2018-2022"}}
  ],
  "research_gaps": [
    {{
      "gap": "specific gap description",
      "why_it_matters": "impact of addressing this",
      "difficulty": "easy|medium|hard",
      "related_papers": [1, 2]
    }}
  ],
  "methodological_trends": "paragraph describing how methods have evolved",
  "open_problems": ["problem1", "problem2", "problem3"],
  "dominant_datasets": ["dataset1", "dataset2"],
  "dominant_methods": ["method1", "method2", "method3"],
  "citation_landscape": "brief paragraph about who cites whom, key foundational works"
}}

Identify at least 5 research gaps."""

    raw = llm(prompt, role="quality", max_tokens=5000)
    return extract_json(raw)
