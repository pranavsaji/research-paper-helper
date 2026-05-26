"""Write each paper section with RAG context. Streams tokens via generator."""
from typing import Any, Generator

from model_router import stream_llm
from tools.vector_store import search_papers


def write_section(
    section: dict[str, Any],
    outline: dict[str, Any],
    topic_config: dict[str, Any],
    idea: dict[str, Any],
    session_id: str,
    papers: list[dict[str, Any]],
) -> Generator[str, None, str]:
    """Yields text tokens; returns the full section text."""
    section_name = section.get("name", "")
    key_points = section.get("key_points", [])
    target_words = section.get("target_words", 500)
    citation_style = topic_config.get("citation_style", "IEEE")
    paper_title = outline.get("paper_title", "")
    contributions = outline.get("contributions_list", [])

    rag_query = f"{section_name} {idea.get('title', '')} {' '.join(key_points[:3])}"
    context_papers = search_papers(session_id, rag_query, n_results=6)
    refs = "\n".join(
        f"[{i+1}] {p.get('title', '')} ({p.get('year', '')}): {p.get('snippet', '')[:300]}"
        for i, p in enumerate(context_papers)
    )

    prompt = f"""You are a senior academic author writing a peer-reviewed journal paper.

Paper Title: {paper_title}
Research Question: {idea.get('research_question')}
Section: {section_name}
Key Points to Cover: {key_points}
Target Word Count: {target_words}
Citation Style: {citation_style}
Paper Contributions: {contributions}

Relevant Papers for Citation:
{refs}

MANDATORY STYLE RULES — violating any of these is unacceptable:
1. NEVER use em-dashes (—) or en-dashes (–). Rewrite any such construction as a separate clause, comma, semicolon, colon, or parentheses.
2. NEVER use AI-cliche phrases: "delve into", "realm of", "it is important to note", "plays a pivotal role", "plays a crucial role", "in today's fast-paced world", "navigate the complexities", "testament to", "game-changer", "leverage the power", "in conclusion", "the bottom line", "unlock the potential", "ever-evolving", "rich tapestry".
3. Use precise, specific language. Replace vague claims with concrete data, equations, or citations.
4. Vary sentence length and structure. Mix short declarative sentences with longer analytical ones.
5. Use field-appropriate hedging where needed (e.g., "suggests", "indicates", "may").
6. Write in third person; avoid first-person singular.
7. Paragraphs: 4-6 sentences each. Begin with a topic sentence; end with a transition or implication.
8. Where data, comparisons, or multi-variable results are described, use a LaTeX table (\\begin{{table}}[h]...\\end{{table}}) instead of prose enumeration.
9. Where a concept would be clarified by a diagram or visual, insert a LaTeX figure placeholder: \\begin{{figure}}[h]\\centering\\includegraphics[width=0.8\\linewidth]{{fig_NAME}}\\caption{{DESCRIPTION}}\\label{{fig:NAME}}\\end{{figure}}

Write the {section_name} section now:
- Cite papers using {citation_style} style inline
- Cover all key points: {key_points}
- Use subsections if appropriate: {section.get('subsections', [])}
- Target: {target_words} words
- Do NOT write the section heading — content only"""

    yield from stream_llm(prompt, role="quality", max_tokens=max(target_words * 2, 1000))


def write_abstract(
    outline: dict[str, Any],
    sections: dict[str, str],
    topic_config: dict[str, Any],
    idea: dict[str, Any],
) -> Generator[str, None, str]:
    """Write the abstract after all sections are complete."""
    intro = sections.get("Introduction", "")[:800]
    conclusion = sections.get("Conclusion", "")[:800]
    keywords = outline.get("abstract_keywords", [])
    contributions = outline.get("contributions_list", [])

    prompt = f"""Write a concise, compelling abstract for this peer-reviewed academic paper.

Paper Title: {outline.get('paper_title')}
Research Question: {idea.get('research_question')}
Hypothesis: {idea.get('hypothesis')}
Key Contributions: {contributions}
Keywords: {keywords}

Introduction excerpt: {intro}
Conclusion excerpt: {conclusion}

STYLE RULES: No em-dashes (—) or en-dashes (–). No AI clichés ("delve into", "realm of", "pivotal role", "game-changer"). Third person. Specific and precise.

Write a 150-250 word abstract:
1. Context and motivation (1-2 sentences)
2. Problem statement (1 sentence)
3. Proposed approach and method (2-3 sentences)
4. Key quantitative results or findings (2 sentences)
5. Significance and implications (1-2 sentences)

Write only the abstract text, no heading."""

    yield from stream_llm(prompt, role="fast", max_tokens=400)
