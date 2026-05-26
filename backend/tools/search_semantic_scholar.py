"""Query Semantic Scholar API with citation graph traversal."""
import asyncio
import os
from typing import Any

import httpx

S2_BASE = "https://api.semanticscholar.org/graph/v1"
FIELDS = "paperId,title,abstract,year,authors,citationCount,referenceCount,venue,externalIds,url,openAccessPdf"


def _headers() -> dict:
    key = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "")
    return {"x-api-key": key} if key else {}


async def search_semantic_scholar(query: str, max_results: int = 20) -> list[dict[str, Any]]:
    params = {"query": query, "limit": min(max_results, 100), "fields": FIELDS}
    async with httpx.AsyncClient(timeout=30, headers=_headers()) as client:
        resp = await client.get(f"{S2_BASE}/paper/search", params=params)
        resp.raise_for_status()

    data = resp.json().get("data", [])
    return [_normalize(p) for p in data]


async def get_paper_references(paper_id: str, limit: int = 10) -> list[dict[str, Any]]:
    """Traverse citation graph — get papers this paper cites."""
    params = {"fields": FIELDS, "limit": limit}
    async with httpx.AsyncClient(timeout=30, headers=_headers()) as client:
        resp = await client.get(f"{S2_BASE}/paper/{paper_id}/references", params=params)
        if resp.status_code != 200:
            return []
    items = resp.json().get("data", [])
    return [_normalize(i.get("citedPaper", {})) for i in items if i.get("citedPaper")]


async def get_paper_citations(paper_id: str, limit: int = 10) -> list[dict[str, Any]]:
    """Traverse citation graph — get papers that cite this paper."""
    params = {"fields": FIELDS, "limit": limit}
    async with httpx.AsyncClient(timeout=30, headers=_headers()) as client:
        resp = await client.get(f"{S2_BASE}/paper/{paper_id}/citations", params=params)
        if resp.status_code != 200:
            return []
    items = resp.json().get("data", [])
    return [_normalize(i.get("citingPaper", {})) for i in items if i.get("citingPaper")]


def _normalize(p: dict) -> dict[str, Any]:
    authors = [a.get("name", "") for a in p.get("authors", [])]
    pdf_url = (p.get("openAccessPdf") or {}).get("url", "")
    return {
        "id": f"s2:{p.get('paperId', '')}",
        "source": "semantic_scholar",
        "title": p.get("title", ""),
        "abstract": p.get("abstract", "") or "",
        "authors": authors,
        "year": str(p.get("year", "")),
        "url": p.get("url", ""),
        "pdf_url": pdf_url,
        "venue": p.get("venue", ""),
        "citation_count": p.get("citationCount", 0),
        "s2_id": p.get("paperId", ""),
    }


if __name__ == "__main__":
    results = asyncio.run(search_semantic_scholar("large language models reasoning", max_results=5))
    for r in results:
        print(r["title"], "|", r["year"], "|", r["citation_count"], "citations")
