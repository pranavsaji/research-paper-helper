"""Parallel literature search across arXiv, Semantic Scholar, PubMed, CrossRef."""
import asyncio
from typing import Any

from tools.search_arxiv import search_arxiv
from tools.search_crossref import search_crossref
from tools.search_pubmed import search_pubmed
from tools.search_semantic_scholar import search_semantic_scholar
from tools.vector_store import upsert_papers


async def run_literature_search(
    session_id: str,
    queries: list[str],
    domain: str,
    max_per_source: int = 20,
) -> list[dict[str, Any]]:
    """Search all sources in parallel, dedup, rank, and store in ChromaDB."""
    primary_query = queries[0] if queries else ""
    all_queries = queries[:3]  # use up to 3 queries

    # decide which sources to hit based on domain
    domain_lower = domain.lower()
    use_pubmed = any(d in domain_lower for d in ["medicine", "biology", "medical", "clinical", "biomedical"])

    tasks = []
    for q in all_queries:
        tasks.append(search_arxiv(q, max_per_source))
        tasks.append(search_semantic_scholar(q, max_per_source))
        if use_pubmed:
            tasks.append(search_pubmed(q, max_per_source // 2))
        else:
            tasks.append(search_crossref(q, max_per_source // 2))

    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_papers: list[dict[str, Any]] = []
    for r in results:
        if isinstance(r, list):
            all_papers.extend(r)

    deduped = _dedup(all_papers)
    ranked = _rank(deduped, primary_query)[:60]

    # Store in vector DB
    upsert_papers(session_id, ranked)

    return ranked


def _dedup(papers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen_titles: set[str] = set()
    unique = []
    for p in papers:
        title_key = p.get("title", "").lower().strip()[:80]
        if title_key and title_key not in seen_titles:
            seen_titles.add(title_key)
            unique.append(p)
    return unique


def _rank(papers: list[dict[str, Any]], query: str) -> list[dict[str, Any]]:
    query_words = set(query.lower().split())

    def score(p: dict) -> float:
        title = (p.get("title", "") or "").lower()
        abstract = (p.get("abstract", "") or "").lower()
        title_hits = sum(1 for w in query_words if w in title)
        abstract_hits = sum(1 for w in query_words if w in abstract)
        citation_boost = min(p.get("citation_count", 0) / 100, 5)
        year_boost = max(0, int(p.get("year", "2000") or 2000) - 2015) * 0.1
        return title_hits * 3 + abstract_hits + citation_boost + year_boost

    return sorted(papers, key=score, reverse=True)
