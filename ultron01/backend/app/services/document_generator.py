"""Renders a DocumentSpecification into real PDF/DOCX files. Deterministic and LLM-free: same spec always
produces the same bytes. Every write goes through Workspace.write_bytes(), so traversal/size/count limits apply
uniformly regardless of format.
"""
from __future__ import annotations

import io
import re
from xml.sax.saxutils import escape as _xml_escape

from app.schemas.document import DocumentFormat, DocumentSpecification, GenerationResult
from app.services.workspace import Workspace, WorkspaceLimitError, WorkspaceSecurityError


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "document"


def _filename(spec: DocumentSpecification, ext: str) -> str:
    return f"{_slug(spec.output_filename or spec.title)}.{ext}"


def _esc(text: str) -> str:
    """Escape for ReportLab's mini-XML Paragraph markup; turn real newlines into <br/> so multi-line text renders."""
    return _xml_escape(text).replace("\n", "<br/>")


# --------------------------------------------------------------------------- PDF (ReportLab, Platypus/flowables)

def generate_pdf(spec: DocumentSpecification, ws: Workspace) -> GenerationResult:
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, LETTER, landscape
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import ListFlowable, ListItem, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        page = A4 if spec.page_size == "A4" else LETTER
        if spec.orientation == "landscape":
            page = landscape(page)

        styles = getSampleStyleSheet()
        heading_styles = {1: styles["Heading1"], 2: styles["Heading2"], 3: styles["Heading3"]}
        quote_style = ParagraphStyle("UltronQuote", parent=styles["Italic"], leftIndent=24, textColor=colors.HexColor("#444444"))

        story = [Paragraph(_esc(spec.title), styles["Title"])]
        if spec.subtitle:
            story.append(Paragraph(_esc(spec.subtitle), styles["Heading2"]))
        if spec.author:
            story.append(Paragraph(_esc(f"By {spec.author}"), styles["Normal"]))
        story.append(Spacer(1, 14))

        for section in spec.sections:
            if section.heading:
                story.append(Paragraph(_esc(section.heading), heading_styles.get(section.level, styles["Heading2"])))
            for para in section.paragraphs:
                story.append(Paragraph(_esc(para), styles["BodyText"]))
                story.append(Spacer(1, 6))
            if section.bullets:
                story.append(ListFlowable(
                    [ListItem(Paragraph(_esc(b), styles["BodyText"])) for b in section.bullets], bulletType="bullet"
                ))
            if section.numbered:
                story.append(ListFlowable(
                    [ListItem(Paragraph(_esc(n), styles["BodyText"])) for n in section.numbered], bulletType="1"
                ))
            if section.quote:
                story.append(Paragraph(_esc(section.quote), quote_style))
            if section.code:
                story.append(Paragraph(_esc(section.code), styles["Code"]))
            if section.table:
                data = [section.table.headers, *section.table.rows]
                table = Table(data, hAlign="LEFT")
                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]))
                story.append(table)
            story.append(Spacer(1, 10))
            if section.page_break_after:
                story.append(PageBreak())

        def _footer(canvas, doc) -> None:
            canvas.saveState()
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.grey)
            canvas.drawString(doc.leftMargin, 1 * cm, spec.title[:80])
            canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, 1 * cm, f"Page {canvas.getPageNumber()}")
            canvas.restoreState()

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=page, title=spec.title, author=spec.author or "",
            topMargin=2 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
        )
        doc.build(story, onFirstPage=_footer, onLaterPages=_footer)

        filename = _filename(spec, "pdf")
        ws.write_bytes(filename, buffer.getvalue())
        return GenerationResult(success=True, format="pdf", workspace_id=ws.workspace_id, filename=filename)
    except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
        return GenerationResult(success=False, format="pdf", workspace_id=ws.workspace_id, message=str(exc))
    except Exception as exc:  # noqa: BLE001 - a renderer failure must become a ToolResult, never a crash
        return GenerationResult(success=False, format="pdf", workspace_id=ws.workspace_id, message=f"PDF rendering failed: {exc}")


# --------------------------------------------------------------------------- DOCX (python-docx)

def _add_page_number_field(paragraph) -> None:
    """python-docx has no high-level API for PAGE fields; this is the documented low-level OOXML pattern."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    paragraph.add_run("Page ")
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(end)


def generate_docx(spec: DocumentSpecification, ws: Workspace) -> GenerationResult:
    try:
        from docx import Document as DocxDocument
        from docx.enum.section import WD_ORIENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Cm

        doc = DocxDocument()
        section = doc.sections[0]
        if spec.orientation == "landscape":
            section.orientation = WD_ORIENT.LANDSCAPE
            section.page_width, section.page_height = section.page_height, section.page_width
        section.left_margin = section.right_margin = Cm(2)
        section.top_margin = section.bottom_margin = Cm(2)

        doc.core_properties.title = spec.title
        if spec.author:
            doc.core_properties.author = spec.author

        footer_p = section.footer.paragraphs[0]
        footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _add_page_number_field(footer_p)

        doc.add_heading(spec.title, level=0)
        if spec.subtitle:
            doc.add_paragraph(spec.subtitle, style="Subtitle")
        if spec.author:
            p = doc.add_paragraph()
            p.add_run(f"By {spec.author}").italic = True

        for sect in spec.sections:
            if sect.heading:
                doc.add_heading(sect.heading, level=sect.level)
            for para in sect.paragraphs:
                doc.add_paragraph(para)
            for b in sect.bullets:
                doc.add_paragraph(b, style="List Bullet")
            for n in sect.numbered:
                doc.add_paragraph(n, style="List Number")
            if sect.quote:
                doc.add_paragraph(sect.quote, style="Quote")
            if sect.code:
                cp = doc.add_paragraph()
                run = cp.add_run(sect.code)
                run.font.name = "Courier New"
            if sect.table:
                table = doc.add_table(rows=1, cols=len(sect.table.headers))
                try:
                    table.style = "Light Grid Accent 1"
                except KeyError:
                    pass  # template without this style: keep python-docx's default table look
                for i, header in enumerate(sect.table.headers):
                    table.rows[0].cells[i].text = header
                for row in sect.table.rows:
                    cells = table.add_row().cells
                    for i, value in enumerate(row):
                        cells[i].text = value
            if sect.page_break_after:
                doc.add_page_break()

        buffer = io.BytesIO()
        doc.save(buffer)

        filename = _filename(spec, "docx")
        ws.write_bytes(filename, buffer.getvalue())
        return GenerationResult(success=True, format="docx", workspace_id=ws.workspace_id, filename=filename)
    except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
        return GenerationResult(success=False, format="docx", workspace_id=ws.workspace_id, message=str(exc))
    except Exception as exc:  # noqa: BLE001
        return GenerationResult(success=False, format="docx", workspace_id=ws.workspace_id, message=f"DOCX rendering failed: {exc}")


_GENERATORS = {"pdf": generate_pdf, "docx": generate_docx}


def generate(fmt: DocumentFormat, spec: DocumentSpecification, ws: Workspace) -> GenerationResult:
    return _GENERATORS[fmt](spec, ws)
