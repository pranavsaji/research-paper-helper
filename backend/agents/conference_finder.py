"""Find worldwide conferences, workshops, and online venues for a research topic."""
from model_router import llm
from tools.json_utils import extract_json


def find_conferences(topic: str, domain: str) -> dict:
    """
    Find conferences, workshops, and online venues for a research topic.

    Returns:
    {
      "us_conferences": [{name, location, tier, deadline, website, scope_match, description}],
      "international_conferences": [{name, location, country, tier, deadline, scope_match, description}],
      "workshops": [{name, affiliated_with, deadline, scope_match}],
      "online_venues": [{name, deadline, scope_match}],
      "submission_tips": str
    }
    """
    prompt = f"""You are an expert academic advisor with up-to-date knowledge of international research conferences.

Research Topic: {topic}
Domain: {domain}

Find the best upcoming conferences, workshops, and online venues for this research. Focus on venues with deadlines in the next 6–12 months where possible. Provide concrete, accurate information.

Return ONLY valid JSON with this exact structure:
{{
  "us_conferences": [
    {{
      "name": "<full conference name>",
      "location": "<city, state>",
      "tier": "<A* | A | B | C | Workshop>",
      "deadline": "<approximate submission deadline, e.g. March 2026>",
      "website": "<conference website URL>",
      "scope_match": "<high | medium | low>",
      "description": "<1 sentence on why this fits the topic>"
    }}
  ],
  "international_conferences": [
    {{
      "name": "<full conference name>",
      "location": "<city>",
      "country": "<country>",
      "tier": "<A* | A | B | C>",
      "deadline": "<approximate submission deadline>",
      "scope_match": "<high | medium | low>",
      "description": "<1 sentence on why this fits the topic>"
    }}
  ],
  "workshops": [
    {{
      "name": "<workshop name>",
      "affiliated_with": "<parent conference, e.g. NeurIPS 2026>",
      "deadline": "<approximate deadline>",
      "scope_match": "<high | medium | low>"
    }}
  ],
  "online_venues": [
    {{
      "name": "<journal or preprint venue name>",
      "deadline": "<rolling | specific deadline>",
      "scope_match": "<high | medium | low>"
    }}
  ],
  "submission_tips": "<2-3 sentence advice on submission strategy for this specific topic and domain>"
}}

Requirements:
- Provide AT LEAST 5 US conferences and 5 international conferences
- Provide AT LEAST 3 workshops
- Provide AT LEAST 2 online venues (e.g. arXiv, open-access journals)
- Prioritize well-known, peer-reviewed venues with genuine scope match
- Tier ratings should use CORE ranking (A*, A, B, C) where applicable"""

    raw = llm(prompt, role="fast", max_tokens=3000)
    try:
        result = extract_json(raw)
    except Exception:
        result = {
            "us_conferences": [],
            "international_conferences": [],
            "workshops": [],
            "online_venues": [],
            "submission_tips": "Could not retrieve conference recommendations. Please consult CORE rankings and dblp.org manually.",
        }

    # Ensure all expected keys are present
    for key in ("us_conferences", "international_conferences", "workshops", "online_venues"):
        if key not in result:
            result[key] = []
    if "submission_tips" not in result:
        result["submission_tips"] = ""

    return result
