"""Query PubMed via NCBI E-utilities for biomedical literature."""
import asyncio
import os
import xml.etree.ElementTree as ET
from typing import Any

import httpx

ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def _params_base() -> dict:
    key = os.getenv("PUBMED_API_KEY", "")
    p = {"tool": "research_paper_helper", "email": "research@helper.ai"}
    if key:
        p["api_key"] = key
    return p


async def search_pubmed(query: str, max_results: int = 20) -> list[dict[str, Any]]:
    base = _params_base()
    async with httpx.AsyncClient(timeout=30) as client:
        search_resp = await client.get(ESEARCH, params={
            **base, "db": "pubmed", "term": query,
            "retmax": max_results, "retmode": "json", "sort": "relevance",
        })
        search_resp.raise_for_status()
        ids = search_resp.json().get("esearchresult", {}).get("idlist", [])

        if not ids:
            return []

        fetch_resp = await client.get(EFETCH, params={
            **base, "db": "pubmed", "id": ",".join(ids),
            "rettype": "xml", "retmode": "xml",
        })
        fetch_resp.raise_for_status()

    root = ET.fromstring(fetch_resp.text)
    papers = []
    for article in root.findall(".//PubmedArticle"):
        pmid = article.findtext(".//PMID", "")
        title = article.findtext(".//ArticleTitle", "") or ""
        abstract_texts = article.findall(".//AbstractText")
        abstract = " ".join((t.text or "") for t in abstract_texts)

        authors = []
        for author in article.findall(".//Author"):
            last = author.findtext("LastName", "")
            first = author.findtext("ForeName", "")
            if last:
                authors.append(f"{last} {first}".strip())

        year = (
            article.findtext(".//PubDate/Year")
            or article.findtext(".//PubDate/MedlineDate", "")[:4]
        )
        journal = article.findtext(".//Journal/Title", "")

        papers.append({
            "id": f"pubmed:{pmid}",
            "source": "pubmed",
            "title": title.strip(),
            "abstract": abstract.strip(),
            "authors": authors,
            "year": str(year),
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            "pdf_url": "",
            "venue": journal,
        })

    return papers


if __name__ == "__main__":
    results = asyncio.run(search_pubmed("CRISPR gene editing clinical trials", max_results=5))
    for r in results:
        print(r["title"], "|", r["year"])
