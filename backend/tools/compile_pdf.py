"""Compile a .tex file to PDF using pdflatex subprocess."""
import asyncio
import subprocess
from pathlib import Path


async def compile_pdf(tex_path: str) -> str:
    """Returns path to generated PDF, or empty string if compilation fails."""
    tex_file = Path(tex_path)
    output_dir = tex_file.parent

    # Run pdflatex twice so references/TOC resolve
    cmd = ["pdflatex", "-interaction=nonstopmode", "-output-directory", str(output_dir), str(tex_file)]

    for _ in range(2):
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()
        except FileNotFoundError:
            # pdflatex not installed — return empty
            return ""

    pdf_path = output_dir / tex_file.with_suffix(".pdf").name
    return str(pdf_path) if pdf_path.exists() else ""


def compile_pdf_sync(tex_path: str) -> str:
    tex_file = Path(tex_path)
    output_dir = tex_file.parent
    cmd = ["pdflatex", "-interaction=nonstopmode", "-output-directory", str(output_dir), str(tex_file)]
    for _ in range(2):
        try:
            subprocess.run(cmd, capture_output=True, timeout=60)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return ""
    pdf_path = output_dir / tex_file.with_suffix(".pdf").name
    return str(pdf_path) if pdf_path.exists() else ""
