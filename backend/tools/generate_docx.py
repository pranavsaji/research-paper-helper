"""Generate a Word (.docx) document from a paper dict."""
import io
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt, RGBColor


# Formats that use Roman numeral section numbering
_ROMAN_FORMATS = {"ieee", "acm", "neurips"}

_ROMAN = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]


def _to_roman(n: int) -> str:
    result = ""
    for value, numeral in _ROMAN:
        while n >= value:
            result += numeral
            n -= value
    return result


def _set_line_spacing(paragraph, spacing: float = 1.15):
    """Set line spacing on a paragraph."""
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    pPr = paragraph._p.get_or_add_pPr()
    spacing_el = OxmlElement("w:spacing")
    # 1.15 line spacing = 276 twips (240 * 1.15)
    spacing_el.set(qn("w:line"), str(int(240 * spacing)))
    spacing_el.set(qn("w:lineRule"), "auto")
    pPr.append(spacing_el)


def _set_page_margins(doc: Document, inches: float = 1.0):
    """Set all page margins to the given number of inches."""
    for section in doc.sections:
        section.top_margin = Inches(inches)
        section.bottom_margin = Inches(inches)
        section.left_margin = Inches(inches)
        section.right_margin = Inches(inches)


def _apply_body_style(paragraph):
    """Apply Times New Roman 12pt, justified, 1.15 line spacing to a paragraph."""
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _set_line_spacing(paragraph, 1.15)
    for run in paragraph.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)


def _add_body_paragraph(doc: Document, text: str) -> None:
    """Add a body paragraph with standard academic formatting."""
    para = doc.add_paragraph(text)
    para.style = doc.styles["Normal"]
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _set_line_spacing(para, 1.15)
    for run in para.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)


def generate_docx(paper_dict: dict, paper_format: str) -> bytes:
    """
    Generate a .docx file from a paper dict and return the file bytes.

    paper_dict keys:
      - title (str)
      - authors (list[str])
      - abstract (str)
      - keywords (list[str])
      - sections (list[{name: str, content: str}])
      - contributions (list[str])

    paper_format: "ieee" | "acm" | "neurips" | "imrad" | "apa"
    """
    fmt = paper_format.lower() if paper_format else "ieee"
    use_roman = fmt in _ROMAN_FORMATS

    doc = Document()
    _set_page_margins(doc, 1.0)

    # ── Title ─────────────────────────────────────────────────────────────────
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_para.add_run(paper_dict.get("title", "Untitled"))
    title_run.bold = True
    title_run.font.size = Pt(16)
    title_run.font.name = "Times New Roman"

    # ── Authors ───────────────────────────────────────────────────────────────
    authors = paper_dict.get("authors", [])
    if authors:
        author_str = ", ".join(authors) if isinstance(authors, list) else str(authors)
        author_para = doc.add_paragraph(author_str)
        author_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in author_para.runs:
            run.font.size = Pt(12)
            run.font.name = "Times New Roman"

    doc.add_paragraph()  # spacer

    # ── Abstract ──────────────────────────────────────────────────────────────
    abstract_text = paper_dict.get("abstract", "")
    if abstract_text:
        abstract_heading = doc.add_paragraph()
        abstract_heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ah_run = abstract_heading.add_run("Abstract")
        ah_run.bold = True
        ah_run.font.size = Pt(12)
        ah_run.font.name = "Times New Roman"

        abstract_para = doc.add_paragraph()
        abstract_para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        # Indent left and right for abstract block
        abstract_para.paragraph_format.left_indent = Inches(0.5)
        abstract_para.paragraph_format.right_indent = Inches(0.5)
        _set_line_spacing(abstract_para, 1.15)
        abs_run = abstract_para.add_run(abstract_text)
        abs_run.italic = True
        abs_run.font.name = "Times New Roman"
        abs_run.font.size = Pt(12)

    # ── Keywords ──────────────────────────────────────────────────────────────
    keywords = paper_dict.get("keywords", [])
    if keywords:
        kw_list = keywords if isinstance(keywords, list) else [str(keywords)]
        kw_para = doc.add_paragraph()
        kw_para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        _set_line_spacing(kw_para, 1.15)
        kw_label = kw_para.add_run("Keywords: ")
        kw_label.bold = True
        kw_label.font.name = "Times New Roman"
        kw_label.font.size = Pt(12)
        kw_text = kw_para.add_run(", ".join(kw_list))
        kw_text.font.name = "Times New Roman"
        kw_text.font.size = Pt(12)

    doc.add_paragraph()  # spacer

    # ── Body Sections ─────────────────────────────────────────────────────────
    sections = paper_dict.get("sections", [])
    # Filter out Abstract and References — handled separately
    body_sections = [
        s for s in sections
        if s.get("name", "").lower() not in ("abstract", "references")
    ]

    for idx, section in enumerate(body_sections, start=1):
        sname = section.get("name", f"Section {idx}")
        content = section.get("content", "")

        # Section heading
        if use_roman:
            heading_text = f"{_to_roman(idx)}. {sname.upper()}"
        else:
            heading_text = f"{idx}. {sname}"

        heading = doc.add_heading(heading_text, level=1)
        heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
        for run in heading.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)
            run.bold = True

        # Split content into paragraphs on blank lines
        if content:
            paragraphs = re.split(r"\n{2,}", content.strip())
            for para_text in paragraphs:
                para_text = para_text.strip()
                if not para_text:
                    continue
                # Check for subsection headings (lines ending without period and short)
                lines = para_text.split("\n")
                if len(lines) == 1 and len(para_text) < 80 and not para_text.endswith("."):
                    # Treat as subsection heading
                    sub_heading = doc.add_paragraph(para_text)
                    sub_heading.style = doc.styles["Normal"]
                    for run in sub_heading.runs:
                        run.bold = True
                        run.italic = True
                        run.font.name = "Times New Roman"
                        run.font.size = Pt(12)
                else:
                    _add_body_paragraph(doc, para_text.replace("\n", " "))

    # ── References section ────────────────────────────────────────────────────
    ref_section = next(
        (s for s in sections if s.get("name", "").lower() == "references"), None
    )
    if ref_section:
        ref_num = len(body_sections) + 1
        if use_roman:
            ref_heading_text = f"{_to_roman(ref_num)}. REFERENCES"
        else:
            ref_heading_text = "References"

        ref_heading = doc.add_heading(ref_heading_text, level=1)
        ref_heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
        for run in ref_heading.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)
            run.bold = True

        ref_content = ref_section.get("content", "")
        if ref_content:
            ref_lines = [line.strip() for line in ref_content.split("\n") if line.strip()]
            for i, line in enumerate(ref_lines, start=1):
                ref_para = doc.add_paragraph(style="List Number")
                ref_para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                _set_line_spacing(ref_para, 1.15)
                ref_run = ref_para.add_run(line)
                ref_run.font.name = "Times New Roman"
                ref_run.font.size = Pt(12)

    # ── Serialize to bytes ─────────────────────────────────────────────────────
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.read()
