"""Query arXiv API and return structured paper metadata."""
import asyncio
import re
import xml.etree.ElementTree as ET
from typing import Any

import httpx

ARXIV_API = "https://export.arxiv.org/api/query"
NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


async def search_arxiv(query: str, max_results: int = 20) -> list[dict[str, Any]]:
    params = {
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": max_results,
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(ARXIV_API, params=params)
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    papers = []
    for entry in root.findall("atom:entry", NS):
        paper_id_raw = entry.findtext("atom:id", "", NS) or ""
        paper_id = re.sub(r"https?://arxiv\.org/abs/", "", paper_id_raw).strip()

        authors = [
            a.findtext("atom:name", "", NS)
            for a in entry.findall("atom:author", NS)
        ]
        categories = [c.get("term", "") for c in entry.findall("atom:category", NS)]

        papers.append({
            "id": f"arxiv:{paper_id}",
            "source": "arxiv",
            "title": (entry.findtext("atom:title", "", NS) or "").strip().replace("\n", " "),
            "abstract": (entry.findtext("atom:summary", "", NS) or "").strip().replace("\n", " "),
            "authors": authors,
            "year": (entry.findtext("atom:published", "", NS) or "")[:4],
            "url": f"https://arxiv.org/abs/{paper_id}",
            "pdf_url": f"https://arxiv.org/pdf/{paper_id}",
            "categories": categories,
        })

    return papers


if __name__ == "__main__":
    results = asyncio.run(search_arxiv("transformer attention mechanisms", max_results=5))
    for r in results:
        print(r["title"], "|", r["year"])
