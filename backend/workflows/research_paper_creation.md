# Workflow: Research Paper Creation (Master SOP)

## Objective
Guide a researcher from a raw topic to a complete, publication-ready academic paper.

## Inputs Required
- Research topic (string)
- Optional: user-uploaded PDFs

## Pipeline Phases

### Phase 1 — Topic Analysis
**Agent:** TopicAnalyst  
**Tool:** None (pure LLM reasoning)  
**Output:** domain, subfields, keywords, search queries, paper format, section structure  
**Edge Cases:**
- If domain is ambiguous, default to `ieee` format
- If topic is too broad, agent will narrow to most researchable subfield

### Phase 2 — Parallel Research (run all 3 simultaneously)
**Agents:** LiteratureSearch, BestPractices, VenueRecommender  
**Tools:** search_arxiv, search_semantic_scholar, search_pubmed/search_crossref  
**Target:** 40–60 unique papers  
**Edge Cases:**
- If arXiv returns <5 results, broaden query and retry once
- If Semantic Scholar rate-limits (429), wait 10s and retry
- If topic is not in arXiv (e.g. humanities), skip arXiv, use CrossRef only

### Phase 3 — Synthesis
**Agent:** SynthesisAgent (uses claude-opus-4-7)  
**Tools:** vector_store (search)  
**Output:** key themes, major contributions, research gaps (≥5), open problems  
**Edge Cases:**
- If <10 papers found, warn user but proceed with available papers
- Synthesis should acknowledge thin literature explicitly

### Phase 4 — Idea Generation
**Agent:** IdeaGenerator (uses claude-opus-4-7)  
**Tools:** vector_store (search for novelty check)  
**Output:** 5 ranked ideas with novelty scores  
**Edge Cases:**
- If all ideas score novelty <0.5, regenerate with more creative prompt
- Always include at least one "safe/incremental" and one "ambitious" idea

### Phase 5 — Await User Selection
State: AWAITING_USER_SELECTION  
User selects 1 idea + optional notes. If user uploads PDFs, ingest before this phase.

### Phase 6 — Outlining
**Agent:** OutlineAgent  
**Output:** section structure, per-section key points, target word counts  
**Format constraint:** must match detected paper_format from Phase 1

### Phase 7 — Writing (section by section)
**Agent:** WritingAgent (uses claude-opus-4-7, streams)  
**Tools:** vector_store (RAG per section)  
**Order:** body sections first, Abstract last  
**Review loop:** ReviewAgent runs after each section; critical/important issues trigger a rewrite

### Phase 8 — Formatting & Save
**Tools:** generate_latex, bibtex_builder, compile_pdf, save_output  
**Output:** `outputs/<topic>/<timestamp>/paper.tex`, `paper.pdf`, `references.bib`, `metadata.json`

## Success Criteria
- All sections written with ≥80% of target word count
- At least 10 citations in BibTeX
- LaTeX compiles without fatal errors
- Output saved to `outputs/` directory

## Error Handling
- Any agent failure: emit SSE error event, continue with remaining pipeline
- LaTeX compile failure: save .tex anyway, note PDF unavailable in metadata
