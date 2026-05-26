"""Enhance a completed paper using analysis findings.

Takes AI-detection signals + quality score insights and rewrites each
section with targeted fixes. Different from feedback_processor because
it operates autonomously from analysis data, not from user text.
"""
from typing import Any, Generator

from model_router import stream_llm


FIX_HINTS: dict[str, str] = {
    "dash": "Remove ALL em-dashes (—) and en-dashes (–). Rewrite those constructions using commas, colons, semicolons, or split into separate sentences.",
    "tricolon": "Break up three-part 'A, B, and C' list patterns. Describe each concept in its own sentence or paragraph instead.",
    "antithesis": "Eliminate 'not X but Y' / 'not only X but also Y' antithesis structures. Rewrite with direct positive statements.",
    "vocab": "Replace every AI-cliché phrase: 'delve into' → 'examine'; 'realm of' → delete; 'pivotal role' → 'central function'; 'game-changer' → specific claim; 'leverage' → 'use'; 'in conclusion' → remove.",
    "rhetoric": "Remove vague importance framing ('it is crucial to note', 'it is worth mentioning'). Replace with a specific fact, number, or citation.",
    "transitions": "Reduce overuse of 'furthermore', 'moreover', 'additionally'. Use more varied connectives: 'however', 'consequently', 'specifically', or start sentences directly.",
    "copula": "Reintroduce natural 'is/are/was/were' constructions where the text sounds stilted from avoiding them.",
    "repetition": "Identify repeated 3-word phrases and rephrase at least two of the three occurrences.",
    "diversity": "Introduce synonyms for technical terms where used repeatedly. Vary sentence openers.",
    "burstiness": "Mix sentence lengths more naturally — add short punchy statements between longer analytical ones.",
    "punchy": "Merge isolated one-sentence paragraphs into adjacent paragraphs or expand them into proper analytical points.",
    "perplexity": "Replace predictable, formulaic word sequences with more specific or idiomatic phrasing.",
}


def enhance_section(
    section_name: str,
    original: str,
    ai_signals: list[dict],
    quality_issues: list[str],
    dimension_comments: list[dict],
    topic_config: dict,
    outline: dict,
) -> Generator[str, None, None]:
    """Stream an enhanced version of a single section."""

    # Collect only the bad/warn signals with fix hints
    triggered = [s for s in ai_signals if s.get("tone") in ("bad", "warn")]
    signal_instructions = []
    for sig in triggered:
        key = sig.get("key", "")
        hint = FIX_HINTS.get(key, "")
        label = sig.get("label", key)
        detail = sig.get("detail", "")
        if hint:
            signal_instructions.append(f"• {label}: {detail}\n  FIX: {hint}")

    # Relevant dimension comments for this section
    dim_notes = []
    for dim in dimension_comments:
        if dim.get("score", 100) < 75:
            dim_notes.append(f"• {dim['name']} ({dim['score']}/100): {dim.get('comment', '')}")

    signals_block = "\n".join(signal_instructions) if signal_instructions else "None"
    quality_block = "\n".join(f"• {q}" for q in quality_issues[:5]) if quality_issues else "None"
    dim_block = "\n".join(dim_notes) if dim_notes else "None"

    citation_style = topic_config.get("citation_style", "IEEE")
    paper_title = outline.get("paper_title", "")

    prompt = f"""You are a professional academic editor enhancing a peer-reviewed paper section.

Paper Title: {paper_title}
Section: {section_name}
Citation Style: {citation_style}

ORIGINAL SECTION TEXT:
{original}

═══════════════════════════════════════════
AI-WRITING SIGNALS TO FIX (most important):
{signals_block}

QUALITY IMPROVEMENTS NEEDED:
{quality_block}

DIMENSION WEAKNESSES:
{dim_block}
═══════════════════════════════════════════

TASK: Rewrite the section above addressing ALL the issues listed. Do not change the research claims, citations, or factual content — only fix the writing style, structure, and AI-detectable patterns.

ABSOLUTE RULES:
- No em-dashes (—) or en-dashes (–). Ever.
- No AI-cliché phrases (delve into, realm of, pivotal role, game-changer, leverage the power, in conclusion, it is important to note, moreover, furthermore used excessively).
- Keep all citation markers [1], [2] etc. exactly as they are.
- Keep the same word count range (±10%).
- Write only the improved section body — no heading, no meta-commentary.

Write the enhanced section now:"""

    yield from stream_llm(prompt, role="quality", max_tokens=max(len(original.split()) * 3, 1500))
