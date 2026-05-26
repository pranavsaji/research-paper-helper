"""Generate AI image prompts for each paper section.

Produces detailed DALL-E 3 / Midjourney / Stable Diffusion prompts that
the user can paste into any image generator to create publication-quality
figures for their paper.
"""
from model_router import llm
from tools.json_utils import extract_json


def generate_figure_prompts(
    sections: dict[str, str],
    outline: dict,
    topic_config: dict,
    idea: dict,
) -> list[dict]:
    """
    Analyse each section and generate image generation prompts for the most
    impactful figures.

    Returns a list of:
    {
      "section": str,
      "figure_title": str,
      "figure_type": str,          # "diagram", "chart", "architecture", "heatmap", etc.
      "placement_hint": str,       # where in the section this figure goes
      "caption": str,              # LaTeX caption text
      "dalle_prompt": str,         # DALL-E 3 prompt (detailed, realistic)
      "midjourney_prompt": str,    # Midjourney prompt with style params
      "sd_prompt": str,            # Stable Diffusion positive prompt
      "latex_placeholder": str,    # Ready-to-paste LaTeX \begin{figure} block
    }
    """
    paper_title = outline.get("paper_title", idea.get("title", ""))
    domain = topic_config.get("domain", "")
    fmt = topic_config.get("format", "ieee").upper()

    section_summaries = []
    for name, content in sections.items():
        if name.lower() in ("abstract", "references"):
            continue
        snippet = content[:600].strip()
        section_summaries.append(f"Section: {name}\n{snippet}")

    sections_text = "\n\n---\n\n".join(section_summaries)

    prompt = f"""You are an expert scientific illustrator and academic figure designer.

Paper Title: {paper_title}
Domain: {domain}
Format: {fmt}

Paper section content:
{sections_text}

For each major section, identify the single most impactful figure or diagram that would strengthen the paper. Focus on:
- System/architecture diagrams
- Conceptual framework diagrams
- Comparison tables or charts
- Workflow/pipeline diagrams
- Results visualizations (heatmaps, bar charts, confusion matrices)
- Theoretical model illustrations

Return ONLY valid JSON — a list of figure objects:
[
  {{
    "section": "<section name>",
    "figure_title": "<short descriptive title, e.g. 'Proposed System Architecture'>",
    "figure_type": "<diagram|chart|architecture|heatmap|flowchart|comparison|illustration>",
    "placement_hint": "<where in the section, e.g. 'after the methodology overview paragraph'>",
    "caption": "<full LaTeX caption text, 1-2 sentences, ends with period>",
    "dalle_prompt": "<extremely detailed DALL-E 3 prompt, 80-120 words, photorealistic or clean diagram style, white background, professional academic illustration, specific colors/layout>",
    "midjourney_prompt": "<Midjourney prompt with --style raw --ar 4:3 --v 6 flags, professional diagram, white background>",
    "sd_prompt": "<Stable Diffusion positive prompt, technical diagram, clean lines, professional, white background, high detail>",
    "latex_placeholder": "\\\\begin{{figure}}[h]\\\\centering\\\\includegraphics[width=0.85\\\\linewidth]{{fig_NAME}}\\\\caption{{CAPTION}}\\\\label{{fig:NAME}}\\\\end{{figure}}"
  }}
]

Generate 1 figure per section (skip Abstract and References). Fill in all fields with specific, high-quality content tailored to this exact paper."""

    raw = llm(prompt, role="quality", max_tokens=4000)
    figures = extract_json(raw)
    if not isinstance(figures, list):
        return []

    # Clean up and validate each figure entry
    required = {"section", "figure_title", "dalle_prompt", "caption", "latex_placeholder"}
    cleaned = []
    for fig in figures:
        if not isinstance(fig, dict):
            continue
        if not required.issubset(fig.keys()):
            continue
        # Build a proper latex_placeholder with actual values
        name_slug = fig["section"].lower().replace(" ", "_")
        caption = fig.get("caption", "")
        fig["latex_placeholder"] = (
            f"\\begin{{figure}}[h]\n"
            f"  \\centering\n"
            f"  \\includegraphics[width=0.85\\linewidth]{{fig_{name_slug}}}\n"
            f"  \\caption{{{caption}}}\n"
            f"  \\label{{fig:{name_slug}}}\n"
            f"\\end{{figure}}"
        )
        cleaned.append(fig)

    return cleaned
