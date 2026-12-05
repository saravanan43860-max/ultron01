"""Renders a PresentationSpecification into a real .pptx with python-pptx. Deterministic and LLM-free.
Every slide is built from the BLANK layout with explicit shapes/textboxes rather than template placeholder
indices - this makes content placement and validation fully deterministic and code-reviewable, since this
environment cannot render-test python-pptx's bundled template layouts directly.
"""
from __future__ import annotations

import re

from app.schemas.pptx import GenerationResult, PresentationSpecification, SlideSpec
from app.services.workspace import WorkspaceLimitError, WorkspaceSecurityError

# 13.333 x 7.5 in EMU-equivalent inches (16:9 widescreen, PowerPoint's modern default)
SLIDE_W, SLIDE_H = 13.333, 7.5
MARGIN = 0.6

THEMES: dict[str, dict[str, str]] = {
    "professional": {"bg": "FFFFFF", "primary": "1F4E79", "accent": "2E75B6", "text": "222222"},
    "academic": {"bg": "FFFFFF", "primary": "5B2C6F", "accent": "8E44AD", "text": "1C1C1C"},
    "minimal": {"bg": "FFFFFF", "primary": "333333", "accent": "999999", "text": "333333"},
    "modern": {"bg": "FFFFFF", "primary": "0EA5E9", "accent": "F97316", "text": "0F172A"},
    "corporate": {"bg": "FFFFFF", "primary": "0B5394", "accent": "CC0000", "text": "1A1A1A"},
    "dark": {"bg": "111111", "primary": "FFFFFF", "accent": "F5B301", "text": "EEEEEE"},
}


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "presentation"


def _filename(spec: PresentationSpecification) -> str:
    return f"{_slug(spec.output_filename or spec.title)}.pptx"


def pin_filename(spec: PresentationSpecification, filename: str) -> PresentationSpecification:
    """Keep an edited presentation's filename stable across edits, even when the title changes
    (same reasoning/pattern as the Excel Agent's pin_filename)."""
    stem = filename[: -len(".pptx")] if filename.endswith(".pptx") else filename
    return spec.model_copy(update={"output_filename": stem})


def _rgb(hex_color: str):
    from pptx.dml.color import RGBColor

    return RGBColor.from_string(hex_color)


def _set_background(slide, theme: dict[str, str]) -> None:
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = _rgb(theme["bg"])


def _textbox(slide, text: str, *, left: float, top: float, width: float, height: float, size: int = 18,
             bold: bool = False, color: str = "000000", align=None, italic: bool = False):
    from pptx.util import Inches, Pt

    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    lines = text.split("\n") if text else [""]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        if align is not None:
            p.alignment = align
        for run in p.runs:
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.italic = italic
            run.font.color.rgb = _rgb(color)
    return box


def _bullets(slide, items: list[str], *, left: float, top: float, width: float, height: float, size: int,
             color: str) -> None:
    from pptx.util import Inches, Pt

    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = f"\u2022  {item}"
        p.space_after = Pt(10)
        for run in p.runs:
            run.font.size = Pt(size)
            run.font.color.rgb = _rgb(color)


def _title_bar(slide, title: str | None, theme: dict[str, str]) -> None:
    if title:
        _textbox(slide, title, left=MARGIN, top=0.4, width=SLIDE_W - 2 * MARGIN, height=1.0,
                  size=30, bold=True, color=theme["primary"])


def _slide_number(slide, index: int, total: int, theme: dict[str, str]) -> None:
    _textbox(slide, f"{index} / {total}", left=SLIDE_W - 1.6, top=SLIDE_H - 0.5, width=1.2, height=0.4,
              size=11, color=theme["accent"])


def _add_table(slide, spec, *, left: float, top: float, width: float, height: float, theme: dict[str, str]) -> None:
    from pptx.util import Inches, Pt

    rows, cols = len(spec.rows) + 1, len(spec.headers)
    table = slide.shapes.add_table(rows, cols, Inches(left), Inches(top), Inches(width), Inches(height)).table
    for c, header in enumerate(spec.headers):
        cell = table.cell(0, c)
        cell.text = header
        cell.text_frame.paragraphs[0].runs[0].font.bold = True
        cell.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
        cell.fill.solid()
        cell.fill.fore_color.rgb = _rgb(theme["primary"])
        cell.text_frame.paragraphs[0].runs[0].font.color.rgb = _rgb("FFFFFF")
    for r, row in enumerate(spec.rows, start=1):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.text = value
            cell.text_frame.paragraphs[0].runs[0].font.size = Pt(12)


def _add_chart(slide, spec, *, left: float, top: float, width: float, height: float) -> None:
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches

    kind = {
        "bar": XL_CHART_TYPE.BAR_CLUSTERED, "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "line": XL_CHART_TYPE.LINE, "pie": XL_CHART_TYPE.PIE,
    }[spec.type]
    data = CategoryChartData()
    data.categories = spec.categories
    data.add_series(spec.series_name, spec.values)
    slide.shapes.add_chart(kind, Inches(left), Inches(top), Inches(width), Inches(height), data)


def _add_diagram(slide, steps, theme: dict[str, str], *, horizontal: bool) -> None:
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt

    n = len(steps)
    if horizontal:
        box_w, gap = min(2.4, (SLIDE_W - 2 * MARGIN - (n - 1) * 0.5) / n), 0.5
        y = SLIDE_H / 2 - 0.5
        x = MARGIN
        for i, step in enumerate(steps):
            shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(box_w), Inches(1.0))
            shape.fill.solid(); shape.fill.fore_color.rgb = _rgb(theme["primary"])
            shape.line.color.rgb = _rgb(theme["accent"])
            tf = shape.text_frame; tf.word_wrap = True
            tf.paragraphs[0].text = step.label
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER
            for run in tf.paragraphs[0].runs:
                run.font.size = Pt(13); run.font.bold = True; run.font.color.rgb = _rgb("FFFFFF")
            x += box_w + gap
            if i < n - 1:
                arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x - gap), Inches(y + 0.3), Inches(gap - 0.1), Inches(0.4))
                arrow.fill.solid(); arrow.fill.fore_color.rgb = _rgb(theme["accent"])
    else:
        box_h = min(0.9, (SLIDE_H - 1.6 - (n - 1) * 0.25) / n)
        x, y = SLIDE_W / 2 - 2.5, 1.6
        for i, step in enumerate(steps):
            shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(5.0), Inches(box_h))
            shape.fill.solid(); shape.fill.fore_color.rgb = _rgb(theme["primary"])
            shape.line.color.rgb = _rgb(theme["accent"])
            tf = shape.text_frame; tf.word_wrap = True
            tf.paragraphs[0].text = step.label
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER
            for run in tf.paragraphs[0].runs:
                run.font.size = Pt(13); run.font.bold = True; run.font.color.rgb = _rgb("FFFFFF")
            y += box_h + 0.25
            if i < n - 1:
                arrow = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x + 2.2), Inches(y - 0.2), Inches(0.6), Inches(0.2))
                arrow.fill.solid(); arrow.fill.fore_color.rgb = _rgb(theme["accent"])


def _build_slide(prs, spec: SlideSpec, theme: dict[str, str], index: int, total: int) -> None:
    from pptx.enum.text import PP_ALIGN

    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    _set_background(slide, theme)
    content_top, content_w = 1.6, SLIDE_W - 2 * MARGIN

    if spec.layout == "title":
        _textbox(slide, spec.title or "", left=MARGIN, top=2.6, width=content_w, height=1.4, size=44, bold=True,
                  color=theme["primary"], align=PP_ALIGN.CENTER)
        if spec.subtitle:
            _textbox(slide, spec.subtitle, left=MARGIN, top=4.0, width=content_w, height=0.8, size=22,
                      color=theme["text"], align=PP_ALIGN.CENTER)
        return  # title slide carries no page number/title-bar

    _title_bar(slide, spec.title, theme)

    if spec.layout == "section":
        _textbox(slide, spec.title or "", left=MARGIN, top=SLIDE_H / 2 - 0.6, width=content_w, height=1.2, size=36,
                  bold=True, color=theme["primary"], align=PP_ALIGN.CENTER)
    elif spec.layout == "title_content" or spec.layout == "summary":
        _bullets(slide, spec.body, left=MARGIN, top=content_top, width=content_w, height=SLIDE_H - content_top - 0.6,
                  size=18, color=theme["text"])
    elif spec.layout in ("two_content", "comparison"):
        half = (content_w - 0.4) / 2
        _bullets(slide, spec.left_column, left=MARGIN, top=content_top, width=half, height=SLIDE_H - content_top - 0.6,
                  size=16, color=theme["text"])
        _bullets(slide, spec.right_column, left=MARGIN + half + 0.4, top=content_top, width=half,
                  height=SLIDE_H - content_top - 0.6, size=16, color=theme["text"])
    elif spec.layout == "table" and spec.table:
        _add_table(slide, spec.table, left=MARGIN, top=content_top, width=content_w, height=SLIDE_H - content_top - 0.6,
                    theme=theme)
    elif spec.layout == "chart" and spec.chart:
        _add_chart(slide, spec.chart, left=MARGIN, top=content_top, width=content_w, height=SLIDE_H - content_top - 0.6)
    elif spec.layout in ("process", "timeline", "diagram"):
        _add_diagram(slide, spec.diagram_steps, theme, horizontal=(spec.layout in ("process", "timeline")))
    elif spec.layout == "image_text":
        _bullets(slide, spec.body, left=MARGIN, top=content_top, width=content_w * 0.55,
                  height=SLIDE_H - content_top - 0.6, size=16, color=theme["text"])
        if spec.image_path:
            from pptx.util import Inches

            slide.shapes.add_picture(spec.image_path, Inches(MARGIN + content_w * 0.6), Inches(content_top),
                                      width=Inches(content_w * 0.4 - 0.2))
    elif spec.layout == "quote":
        _textbox(slide, f"\u201c{spec.quote}\u201d", left=1.2, top=2.6, width=SLIDE_W - 2.4, height=2.0, size=28,
                  italic=True, color=theme["primary"], align=PP_ALIGN.CENTER)
        if spec.quote_author:
            _textbox(slide, f"\u2014 {spec.quote_author}", left=1.2, top=4.6, width=SLIDE_W - 2.4, height=0.6,
                      size=16, color=theme["text"], align=PP_ALIGN.CENTER)
    elif spec.layout == "closing":
        _textbox(slide, spec.title or "Thank you", left=MARGIN, top=SLIDE_H / 2 - 0.6, width=content_w, height=1.2,
                  size=36, bold=True, color=theme["primary"], align=PP_ALIGN.CENTER)
        if spec.subtitle:
            _textbox(slide, spec.subtitle, left=MARGIN, top=SLIDE_H / 2 + 0.5, width=content_w, height=0.6,
                      size=18, color=theme["text"], align=PP_ALIGN.CENTER)
    elif spec.body:  # fallback: any layout that still carries plain body text
        _bullets(slide, spec.body, left=MARGIN, top=content_top, width=content_w, height=SLIDE_H - content_top - 0.6,
                  size=18, color=theme["text"])

    _slide_number(slide, index, total, theme)

    if spec.notes:
        slide.notes_slide.notes_text_frame.text = spec.notes


def generate_pptx(spec: PresentationSpecification, ws, *, max_slides: int = 100) -> GenerationResult:
    try:
        if len(spec.slides) > max_slides:
            return GenerationResult(success=False, workspace_id=ws.workspace_id,
                                     message=f"the presentation has {len(spec.slides)} slides, exceeding the {max_slides}-slide limit")

        from pptx import Presentation as PptxDocument
        from pptx.util import Inches

        prs = PptxDocument()
        prs.slide_width = Inches(SLIDE_W)
        prs.slide_height = Inches(SLIDE_H)
        theme = THEMES.get(spec.theme, THEMES["professional"])
        total = len(spec.slides)
        for i, slide_spec in enumerate(spec.slides, start=1):
            _build_slide(prs, slide_spec, theme, i, total)

        import io

        buffer = io.BytesIO()
        prs.save(buffer)

        filename = _filename(spec)
        ws.write_bytes(filename, buffer.getvalue())
        return GenerationResult(success=True, workspace_id=ws.workspace_id, filename=filename)
    except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
        return GenerationResult(success=False, workspace_id=ws.workspace_id, message=str(exc))
    except Exception as exc:  # noqa: BLE001 - a renderer failure must become a ToolResult, never a crash
        return GenerationResult(success=False, workspace_id=ws.workspace_id, message=f"PowerPoint rendering failed: {exc}")
