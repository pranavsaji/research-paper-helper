"""Persist paper files to outputs/<topic>/<timestamp>/."""
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

OUTPUTS_DIR = Path(__file__).parent.parent.parent / "outputs"


def save_output(
    topic: str,
    latex: str,
    bibtex: str,
    metadata: dict[str, Any],
    pdf_path: str = "",
) -> str:
    """Saves all paper files and returns the output directory path."""
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")[:50]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = OUTPUTS_DIR / slug / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)

    (output_dir / "paper.tex").write_text(latex, encoding="utf-8")
    (output_dir / "references.bib").write_text(bibtex, encoding="utf-8")
    (output_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Copy PDF if it was compiled
    if pdf_path and Path(pdf_path).exists():
        import shutil
        shutil.copy2(pdf_path, output_dir / "paper.pdf")

    return str(output_dir)
