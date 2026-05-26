# Workflow: Literature Search

## Objective
Find the most relevant papers for a research topic across multiple academic databases.

## Tools Used
- `tools/search_arxiv.py` — preprints and CS/physics/math papers
- `tools/search_semantic_scholar.py` — broad academic search + citation graph
- `tools/search_pubmed.py` — biomedical/clinical (domain-conditional)
- `tools/search_crossref.py` — DOI resolution + journal metadata (non-biomedical)
- `tools/vector_store.py` — store all results for downstream RAG

## Search Strategy

### Query Construction
1. Use up to 3 queries from TopicAnalyst: primary, secondary, methodological
2. Run all queries against all applicable sources in parallel (asyncio.gather)
3. Total target: 40–60 unique papers

### Source Selection by Domain
| Domain | Sources |
|--------|---------|
| CS/ML/AI | arXiv + Semantic Scholar + CrossRef |
| Medicine/Biology | Semantic Scholar + PubMed + CrossRef |
| Physics/Chemistry | arXiv + Semantic Scholar + CrossRef |
| Social Science/Psychology | Semantic Scholar + CrossRef |
| Engineering | arXiv + Semantic Scholar + CrossRef |

### Deduplication
- Key: normalized title (lowercase, first 80 chars)
- Keep first occurrence per key

### Ranking Algorithm
```
score = title_hits×3 + abstract_hits + citation_boost + year_boost
citation_boost = min(citation_count/100, 5)
year_boost = max(0, year - 2015) × 0.1
```

### Rate Limits
- Semantic Scholar free tier: 100 req/5min — add API key to increase
- arXiv: 3 req/second — do not parallelize more than 3 arXiv calls
- PubMed without API key: 3 req/second; with key: 10/second
- CrossRef: no hard limit but use `mailto` param

### Citation Graph Traversal (optional, on-demand)
Call `get_paper_references()` and `get_paper_citations()` on top 5 ranked S2 papers to surface foundational and follow-up work.

## Output
List of paper dicts stored in session + upserted to ChromaDB collection `s-{session_id}`.
