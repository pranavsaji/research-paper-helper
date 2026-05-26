"""LLM-based paper quality scorer across 10 academic dimensions."""
import json

from model_router import llm
from tools.json_utils import extract_json


def score_paper_quality(
    sections: dict[str, str],
    outline: dict,
    topic_config: dict,
) -> dict:
    """
    Score a research paper's quality across 10 dimensions using the LLM.

    Returns:
    {
      "overall_score": 0-100,
      "dimensions": [
        {"name": str, "score": 0-100, "comment": str}
      ],
      "strengths": [str],
      "weaknesses": [str],
      "improvement_suggestions": [str]
    }
    """
    paper_title = outline.get("paper_title", "Untitled")
    paper_format = topic_config.get("format", "ieee").upper()
    domain = topic_config.get("domain", "")

    # Build a compact text snapshot for scoring (first 600 chars per section)
    section_preview = []
    for name, content in sections.items():
        snippet = content[:600].strip()
        section_preview.append(f"### {name}\n{snippet}")
    sections_text = "\n\n".join(section_preview)

    prompt = f"""You are a senior academic reviewer evaluating a research paper for publication.

Paper Title: {paper_title}
Target Format: {paper_format}
Domain: {domain}

---
PAPER SECTIONS (excerpts):
{sections_text}
---

Score this paper on ALL TEN of the following dimensions. Be honest and critical — most papers have real weaknesses.

Dimensions to score (each 0–100):
1. Abstract Quality — clarity, completeness, presence of key results and keywords
2. Introduction Strength — hook, gap statement, clear contributions
3. Methodology Rigor — detail, reproducibility, justification of approach
4. Results Clarity — presentation of results, statistics, figures/tables mentioned
5. Discussion Depth — interpretation of results, limitations, future work
6. Conclusion Impact — summarizes contributions clearly, points to future directions
7. Citation Density & Quality — appropriate number of citations, no obvious gaps
8. Writing Style — academic tone, grammar, coherence, transitions
9. Format Compliance — matches {paper_format} conventions (structure, headings, style)
10. Overall Novelty — how original the contribution appears given the domain

Return ONLY valid JSON with this exact structure:
{{
  "overall_score": <integer 0-100, weighted average>,
  "dimensions": [
    {{"name": "Abstract Quality", "score": <integer 0-100>, "comment": "<1-2 sentence honest assessment>"}},
    {{"name": "Introduction Strength", "score": <integer>, "comment": "<assessment>"}},
    {{"name": "Methodology Rigor", "score": <integer>, "comment": "<assessment>"}},
    {{"name": "Results Clarity", "score": <integer>, "comment": "<assessment>"}},
    {{"name": "Discussion Depth", "score": <integer>, "comment": "<assessment>"}},
    {{"name": "Conclusion Impact", "score": <integer>, "comment": "<assessment>"}},
    {{"name": "Citation Density & Quality", "score": <integer>, "comment": "<assessment>"}},
    {{"name": "Writing Style", "score": <integer>, "comment": "<assessment>"}},
    {{"name": "Format Compliance", "score": <integer>, "comment": "<assessment>"}},
    {{"name": "Overall Novelty", "score": <integer>, "comment": "<assessment>"}}
  ],
  "strengths": ["<strength 1>", "<strength 2>", "<strength 3>"],
  "weaknesses": ["<weakness 1>", "<weakness 2>", "<weakness 3>"],
  "improvement_suggestions": ["<suggestion 1>", "<suggestion 2>", "<suggestion 3>", "<suggestion 4>"]
}}"""

    raw = llm(prompt, role="fast", max_tokens=2000)
    try:
        result = extract_json(raw)
    except Exception:
        # Fallback: return a neutral result if parsing fails
        result = {
            "overall_score": 50,
            "dimensions": [
                {"name": name, "score": 50, "comment": "Could not evaluate."}
                for name in [
                    "Abstract Quality", "Introduction Strength", "Methodology Rigor",
                    "Results Clarity", "Discussion Depth", "Conclusion Impact",
                    "Citation Density & Quality", "Writing Style", "Format Compliance",
                    "Overall Novelty",
                ]
            ],
            "strengths": [],
            "weaknesses": ["Scoring failed — raw response could not be parsed."],
            "improvement_suggestions": [],
        }

    # Recompute overall_score as mean of dimension scores if not set correctly
    dims = result.get("dimensions", [])
    if dims and (not isinstance(result.get("overall_score"), (int, float)) or result["overall_score"] == 0):
        result["overall_score"] = round(sum(d["score"] for d in dims) / len(dims))

    return result
