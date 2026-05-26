"""ChromaDB vector store — embed, search, delete papers."""
import hashlib
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings

DB_PATH = str(Path(__file__).parent.parent.parent / ".chroma")


def _client() -> chromadb.PersistentClient:
    return chromadb.PersistentClient(path=DB_PATH, settings=Settings(anonymized_telemetry=False))


def _collection(session_id: str):
    client = _client()
    # ChromaDB collection names must be 3-63 chars, alphanumeric + hyphens
    safe_id = f"s-{session_id.replace('-', '')[:40]}"
    return client.get_or_create_collection(name=safe_id, metadata={"hnsw:space": "cosine"})


def upsert_papers(session_id: str, papers: list[dict[str, Any]]) -> int:
    col = _collection(session_id)
    docs, ids, metas = [], [], []
    for p in papers:
        text = f"{p.get('title', '')} {p.get('abstract', '')}"[:2000]
        if not text.strip():
            continue
        uid = hashlib.md5(text.encode()).hexdigest()
        docs.append(text)
        ids.append(uid)
        metas.append({
            "title": p.get("title", "")[:500],
            "authors": ", ".join(p.get("authors", []))[:300],
            "year": str(p.get("year", "")),
            "url": p.get("url", "")[:500],
            "source": p.get("source", ""),
            "paper_id": p.get("id", "")[:200],
        })

    if docs:
        col.upsert(documents=docs, ids=ids, metadatas=metas)
    return len(docs)


def search_papers(session_id: str, query: str, n_results: int = 8) -> list[dict[str, Any]]:
    col = _collection(session_id)
    count = col.count()
    if count == 0:
        return []

    results = col.query(
        query_texts=[query],
        n_results=min(n_results, count),
        include=["documents", "metadatas", "distances"],
    )

    papers = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for doc, meta, dist in zip(docs, metas, distances):
        papers.append({**meta, "snippet": doc[:400], "similarity": round(1 - dist, 3)})

    return papers


def delete_session(session_id: str):
    client = _client()
    safe_id = f"s-{session_id.replace('-', '')[:40]}"
    try:
        client.delete_collection(safe_id)
    except Exception:
        pass


def count_papers(session_id: str) -> int:
    return _collection(session_id).count()
