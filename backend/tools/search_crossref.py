"""CrossRef API — journal metadata, DOI resolution, venue impact factors."""
import asyncio
from typing import Any

import httpx

CROSSREF_BASE = "https://api.crossref.org/works"
CROSSREF_JOURNALS = "https://api.crossref.org/journals"


async def search_crossref(query: str, max_results: int = 15) -> list[dict[str, Any]]:
    params = {
        "query": query,
        "rows": max_results,
        "select": "DOI,title,author,published,abstract,container-title,URL,is-referenced-by-count",
        "mailto": "research@helper.ai",
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(CROSSREF_BASE, params=params)
        if resp.status_code != 200:
            return []

    items = resp.json().get("message", {}).get("items", [])
    papers = []
    for item in items:
        authors = []
        for a in item.get("author", []):
            name = f"{a.get('given', '')} {a.get('family', '')}".strip()
            if name:
                authors.append(name)

        pub_date = item.get("published", {})
        parts = pub_date.get("date-parts", [[""]])[0] if pub_date else [""]
        year = str(parts[0]) if parts else ""

        title_list = item.get("title", [])
        title = title_list[0] if title_list else ""
        venue_list = item.get("container-title", [])
        venue = venue_list[0] if venue_list else ""

        papers.append({
            "id": f"doi:{item.get('DOI', '')}",
            "source": "crossref",
            "title": title,
            "abstract": item.get("abstract", "") or "",
            "authors": authors,
            "year": year,
            "url": item.get("URL", ""),
            "pdf_url": "",
            "venue": venue,
            "doi": item.get("DOI", ""),
            "citation_count": item.get("is-referenced-by-count", 0),
        })

    return papers


async def get_journal_info(journal_name: str) -> dict[str, Any]:
    params = {"query": journal_name, "rows": 3}
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(CROSSREF_JOURNALS, params=params)
        if resp.status_code != 200:
            return {}

    items = resp.json().get("message", {}).get("items", [])
    if not items:
        return {}

    j = items[0]
    return {
        "title": j.get("title", ""),
        "publisher": j.get("publisher", ""),
        "issn": j.get("ISSN", []),
        "subjects": [s.get("name", "") for s in j.get("subjects", [])],
    }


if __name__ == "__main__":
    results = asyncio.run(search_crossref("deep learning natural language processing", max_results=5))
    for r in results:
        print(r["title"], "|", r["venue"], "|", r["year"])
