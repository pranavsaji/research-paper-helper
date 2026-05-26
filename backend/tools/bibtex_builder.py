"""Assemble a .bib file from collected paper metadata."""
import re
from typing import Any


def _make_key(paper: dict[str, Any]) -> str:
    authors = paper.get("authors", [])
    first_author = authors[0].split()[-1] if authors else "Unknown"
    year = paper.get("year", "0000")
    title_words = re.sub(r"[^a-zA-Z0-9 ]", "", paper.get("title", "")).split()
    title_word = title_words[0] if title_words else "Untitled"
    return f"{first_author}{year}{title_word}"


def _escape_latex(s: str) -> str:
    return s.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#")


def build_bibtex(papers: list[dict[str, Any]]) -> str:
    entries = []
    seen_keys: set[str] = set()

    for p in papers:
        key = _make_key(p)
        # deduplicate keys
        base_key = key
        counter = 1
        while key in seen_keys:
            key = f"{base_key}{counter}"
            counter += 1
        seen_keys.add(key)

        authors_str = " and ".join(p.get("authors", ["Unknown"]))
        title = _escape_latex(p.get("title", "Untitled"))
        year = p.get("year", "")
        venue = _escape_latex(p.get("venue", ""))
        url = p.get("url", "")
        doi = p.get("doi", "")
        abstract = _escape_latex(p.get("abstract", "")[:500])

        entry_type = "article" if venue else "misc"

        lines = [f"@{entry_type}{{{key},"]
        lines.append(f"  title = {{{title}}},")
        lines.append(f"  author = {{{authors_str}}},")
        if year:
            lines.append(f"  year = {{{year}}},")
        if venue:
            lines.append(f"  journal = {{{venue}}},")
        if doi:
            lines.append(f"  doi = {{{doi}}},")
        if url:
            lines.append(f"  url = {{{url}}},")
        if abstract:
            lines.append(f"  abstract = {{{abstract}}},")
        lines.append("}")

        entries.append("\n".join(lines))

    return "\n\n".join(entries)
