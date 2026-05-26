# Workflow: Output Management

## Objective
Persist all paper artifacts in a structured, retrievable format.

## Tool: save_output.py

## Directory Structure
```
outputs/
  <topic-slug>/
    <YYYYMMDD_HHMMSS>/
      paper.tex          ← LaTeX source
      paper.pdf          ← compiled PDF (if pdflatex available)
      references.bib     ← BibTeX file
      metadata.json      ← topic, idea, format, paper count, outline
```

## topic-slug Rules
- Lowercase, alphanumeric + hyphens only
- Max 50 characters
- Example: "transformer-attention-mechanisms"

## metadata.json Schema
```json
{
  "topic": "original topic string",
  "idea": { ...selected idea object },
  "format": "ieee|neurips|acm|imrad|apa",
  "citation_style": "IEEE|NeurIPS|APA 7th edition|...",
  "paper_count": 42,
  "outline": { ...full outline object }
}
```

## PDF Compilation
- Requires `pdflatex` on system PATH
- If not available, .tex is saved without PDF — user can compile via Overleaf
- pdflatex runs twice to resolve cross-references

## Export Formats Available
| Format | File | Notes |
|--------|------|-------|
| LaTeX | paper.tex | Primary format — full formatting |
| PDF | paper.pdf | Requires pdflatex |
| BibTeX | references.bib | Up to 30 papers |
| Overleaf | .zip of tex+bib | User can upload to Overleaf.com |

## Cleanup Policy
- `.tmp/` files are deleted after save completes
- ChromaDB collections persist per session for feedback rounds
