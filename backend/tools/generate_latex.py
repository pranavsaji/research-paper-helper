"""Render a paper dict into LaTeX using Jinja2 templates."""
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


def generate_latex(paper: dict[str, Any], format_name: str) -> str:
    """
    paper: { title, authors, abstract, sections: [{name, content}], references: [...] }
    format_name: ieee | acm | apa | imrad | neurips
    """
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="<<",
        variable_end_string=">>",
        comment_start_string="<#",
        comment_end_string="#>",
    )

    template_file = f"{format_name}.tex.j2"
    # fallback to ieee if template not found
    if not (TEMPLATES_DIR / template_file).exists():
        template_file = "ieee.tex.j2"

    template = env.get_template(template_file)
    return template.render(**paper)
