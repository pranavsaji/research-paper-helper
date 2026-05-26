"""Decomposes the user's research topic and detects domain + paper format."""
from typing import Any

from model_router import llm
from tools.json_utils import extract_json

DOMAIN_FORMAT_MAP = {
    "cs": "ieee", "computer science": "ieee", "machine learning": "neurips",
    "artificial intelligence": "neurips", "deep learning": "neurips",
    "natural language processing": "neurips", "nlp": "neurips",
    "computer vision": "neurips", "robotics": "ieee",
    "medicine": "imrad", "biology": "imrad", "medical": "imrad",
    "clinical": "imrad", "biomedical": "imrad", "genetics": "imrad",
    "psychology": "apa", "social science": "apa", "sociology": "apa",
    "education": "apa", "neuroscience": "apa",
    "physics": "aps", "chemistry": "aps", "materials": "aps",
    "engineering": "ieee",
    "economics": "apa", "finance": "apa",
    "humanities": "mla", "history": "mla", "literature": "mla",
}

CITATION_STYLES = {
    "ieee": "IEEE", "neurips": "NeurIPS", "acm": "ACM",
    "imrad": "Vancouver", "apa": "APA 7th edition",
    "aps": "APS numbered", "mla": "MLA 9th edition",
}

SECTION_STRUCTURES = {
    "ieee": ["Abstract", "Introduction", "Related Work", "Methodology", "Experiments", "Results", "Discussion", "Conclusion", "References"],
    "neurips": ["Abstract", "Introduction", "Related Work", "Background", "Method", "Experiments", "Results", "Conclusion", "References"],
    "acm": ["Abstract", "Introduction", "Related Work", "Design", "Implementation", "Evaluation", "Discussion", "Conclusion", "References"],
    "imrad": ["Abstract", "Introduction", "Methods", "Results", "Discussion", "Conclusion", "References"],
    "apa": ["Abstract", "Introduction", "Method", "Results", "Discussion", "Conclusion", "References"],
    "aps": ["Abstract", "Introduction", "Theory", "Experimental Methods", "Results", "Discussion", "Conclusion", "References"],
    "mla": ["Introduction", "Background", "Argument", "Counter-arguments", "Analysis", "Conclusion", "Works Cited"],
}


def analyze_topic(topic: str) -> dict[str, Any]:
    prompt = f"""Analyze this research topic and return a JSON object.

Topic: "{topic}"

Return ONLY valid JSON with this exact structure:
{{
  "domain": "the primary academic domain (e.g. machine learning, biology, psychology)",
  "subfields": ["subfield1", "subfield2", "subfield3"],
  "keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"],
  "search_queries": ["query1 for arxiv/s2", "query2", "query3"],
  "paper_type": "empirical|theoretical|survey|review|case_study",
  "audience": "brief description of target academic audience",
  "format": "ieee|neurips|acm|imrad|apa|aps|mla"
}}"""

    raw = llm(prompt, role="fast", max_tokens=1024)
    result = extract_json(raw)

    domain_lower = result.get("domain", "").lower()
    for key, fmt in DOMAIN_FORMAT_MAP.items():
        if key in domain_lower:
            if result.get("format") not in CITATION_STYLES:
                result["format"] = fmt
            break

    if result.get("format") not in CITATION_STYLES:
        result["format"] = "ieee"

    result["citation_style"] = CITATION_STYLES[result["format"]]
    result["section_structure"] = SECTION_STRUCTURES[result["format"]]
    result["topic"] = topic

    return result
