"""Extract structured text from PDF files using PyMuPDF."""
import re
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF


def parse_pdf(file_path: str) -> dict[str, Any]:
    """Return structured sections extracted from an academic PDF."""
    doc = fitz.open(file_path)
    full_text = "\n".join(page.get_text() for page in doc)
    doc.close()

    title = _extract_title(full_text)
    abstract = _extract_section(full_text, "abstract")
    introduction = _extract_section(full_text, "introduction")
    conclusion = _extract_section(full_text, r"conclusion|concluding remarks")

    return {
        "file": Path(file_path).name,
        "title": title,
        "abstract": abstract,
        "introduction": introduction,
        "conclusion": conclusion,
        "full_text": full_text[:8000],  # cap for embedding
        "char_count": len(full_text),
    }


def _extract_title(text: str) -> str:
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    # Title is typically one of the first non-trivial lines
    for line in lines[:10]:
        if len(line) > 20 and not line.lower().startswith("abstract"):
            return line
    return lines[0] if lines else ""


def _extract_section(text: str, section_name: str) -> str:
    pattern = rf"(?i)\b{section_name}\b[\s\n]*(.*?)(?=\n[A-Z][A-Z\s]{{3,}}\n|\Z)"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()[:2000]
    return ""


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        result = parse_pdf(sys.argv[1])
        print("Title:", result["title"])
        print("Abstract:", result["abstract"][:300])
