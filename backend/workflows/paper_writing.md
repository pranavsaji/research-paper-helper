# Workflow: Paper Writing

## Objective
Generate each paper section sequentially, with RAG-grounded content and peer review loop.

## Agent: WritingAgent (claude-opus-4-7, streaming)
## Agent: ReviewAgent (claude-sonnet-4-6)

## Section Writing Order
1. All body sections in outline order (skipping Abstract and References)
2. Abstract written LAST (after all body sections are done)
3. References generated from BibTeX — not written by AI

## Per-Section Process
```
1. WritingAgent queries ChromaDB for top 6 relevant papers (RAG)
2. Prompt includes: section name, key points, target words, citation style, paper context
3. Stream tokens to frontend via SSE
4. ReviewAgent evaluates: quality (0-10), coherence, citation quality, argument strength
5. If needs_revision AND priority in [critical, important]: WritingAgent rewrites
6. Final section text saved to session["sections"][section_name]
```

## Writing Quality Standards
- **Citation density:** match field standard (e.g., ML: 2-4 per paragraph; medicine: higher)
- **Tone:** formal academic, active voice preferred in CS, passive acceptable in medicine
- **Hedging:** use appropriate epistemic hedging ("suggests", "indicates", "may")
- **Contributions:** explicitly stated in Introduction

## Abstract Writing (after all sections)
- 150-250 words
- Structure: Context → Problem → Approach → Results → Significance
- Must contain all abstract_keywords from outline
- No self-referential phrases ("In this paper, we...")

## Review Criteria
| Score | Meaning |
|-------|---------|
| 9-10 | Publication ready |
| 7-8 | Minor revisions |
| 5-6 | Major revisions needed |
| <5 | Rewrite required |

## Known Constraints
- claude-opus-4-7 may be slow for long sections — stream to keep UX responsive
- RAG context capped at 6 papers per section to avoid prompt overflow
- Each section gets exactly 1 review round (not infinite loop)
