import uuid
import zipfile

import pytest
from pptx import Presentation as PptxDocument

from app.schemas.pptx import PresentationSpecification
from app.services.pptx_generator import generate_pptx
from app.services.workspace import WorkspaceManager


def ws(tmp_path, max_file_size=20_000_000):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=max_file_size).create(uuid.uuid4(), category="presentations")


def slide(**over):
    base = {"layout": "title_content", "title": "Key Points", "body": ["Point one", "Point two"]}
    base.update(over)
    return base


def spec(**over):
    base = {"title": "AI Overview", "slides": [
        {"layout": "title", "title": "AI Overview", "subtitle": "An introduction"}, slide(),
    ]}
    base.update(over)
    return PresentationSpecification.model_validate(base)


def load(workspace, result):
    return PptxDocument(str(workspace.resolve(result.filename)))


def all_text(slide) -> str:
    return " ".join(shape.text_frame.text for shape in slide.shapes if shape.has_text_frame)


def test_creates_a_real_pptx(tmp_path):
    workspace = ws(tmp_path)
    result = generate_pptx(spec(), workspace)
    assert result.success and result.filename == "ai-overview.pptx"
    path = workspace.resolve(result.filename)
    assert zipfile.is_zipfile(path)
    assert len(load(workspace, result).slides) == 2


def test_title_slide_contains_title_and_subtitle(tmp_path):
    workspace = ws(tmp_path)
    prs = load(workspace, generate_pptx(spec(), workspace))
    text = all_text(prs.slides[0])
    assert "AI Overview" in text and "An introduction" in text


def test_title_content_slide_contains_bullets(tmp_path):
    workspace = ws(tmp_path)
    prs = load(workspace, generate_pptx(spec(), workspace))
    text = all_text(prs.slides[1])
    assert "Key Points" in text and "Point one" in text and "Point two" in text


def test_widescreen_dimensions(tmp_path):
    from pptx.util import Inches

    workspace = ws(tmp_path)
    prs = load(workspace, generate_pptx(spec(), workspace))
    assert prs.slide_width == Inches(13.333) and prs.slide_height == Inches(7.5)


def test_section_slide(tmp_path):
    workspace = ws(tmp_path)
    s = spec(slides=[{"layout": "section", "title": "Part Two"}])
    prs = load(workspace, generate_pptx(s, workspace))
    assert "Part Two" in all_text(prs.slides[0])


def test_two_content_and_comparison_slides(tmp_path):
    workspace = ws(tmp_path)
    s = spec(slides=[
        {"layout": "two_content", "title": "Pros and Cons", "left_column": ["Fast"], "right_column": ["Expensive"]},
        {"layout": "comparison", "title": "Languages", "left_column": ["Python: easy"], "right_column": ["C++: fast"]},
    ])
    prs = load(workspace, generate_pptx(s, workspace))
    assert "Fast" in all_text(prs.slides[0]) and "Expensive" in all_text(prs.slides[0])
    assert "Python: easy" in all_text(prs.slides[1]) and "C++: fast" in all_text(prs.slides[1])


def test_real_table_is_created_with_correct_content(tmp_path):
    workspace = ws(tmp_path)
    s = spec(slides=[{"layout": "table", "title": "Comparison",
                       "table": {"headers": ["Lang", "Speed"], "rows": [["Python", "Slow"], ["C++", "Fast"]]}}])
    prs = load(workspace, generate_pptx(s, workspace))
    tables = [sh.table for sh in prs.slides[0].shapes if sh.has_table]
    assert len(tables) == 1
    table = tables[0]
    assert table.cell(0, 0).text == "Lang" and table.cell(1, 1).text == "Slow" and table.cell(2, 1).text == "Fast"


@pytest.mark.parametrize("chart_type", ["bar", "column", "line", "pie"])
def test_real_chart_is_created(tmp_path, chart_type):
    workspace = ws(tmp_path)
    s = spec(slides=[{"layout": "chart", "title": "Sales",
                       "chart": {"type": chart_type, "title": "Sales", "categories": ["Jan", "Feb"],
                                 "series_name": "Revenue", "values": [100, 200]}}])
    result = generate_pptx(s, workspace)
    assert result.success, result.message
    prs = load(workspace, result)
    charts = [sh.chart for sh in prs.slides[0].shapes if sh.has_chart]
    assert len(charts) == 1
    plot = charts[0].plots[0]
    assert list(plot.categories) == ["Jan", "Feb"]


@pytest.mark.parametrize("layout", ["process", "timeline", "diagram"])
def test_diagram_layouts_create_real_shapes_with_labels(tmp_path, layout):
    workspace = ws(tmp_path)
    s = spec(slides=[{"layout": layout, "title": "Flow",
                       "diagram_steps": [{"label": "Query"}, {"label": "Embed"}, {"label": "Search"}]}])
    prs = load(workspace, generate_pptx(s, workspace))
    text = all_text(prs.slides[0])
    assert "Query" in text and "Embed" in text and "Search" in text
    shape_count = len(list(prs.slides[0].shapes))
    assert shape_count >= 3 + 2  # 3 step boxes + at least 2 arrows + title


def test_quote_slide(tmp_path):
    workspace = ws(tmp_path)
    s = spec(slides=[{"layout": "quote", "quote": "Data is the new oil.", "quote_author": "Anonymous"}])
    prs = load(workspace, generate_pptx(s, workspace))
    text = all_text(prs.slides[0])
    assert "Data is the new oil." in text and "Anonymous" in text


def test_closing_slide(tmp_path):
    workspace = ws(tmp_path)
    s = spec(slides=[{"layout": "closing", "title": "Thank You", "subtitle": "Questions?"}])
    prs = load(workspace, generate_pptx(s, workspace))
    text = all_text(prs.slides[0])
    assert "Thank You" in text and "Questions?" in text


def test_speaker_notes_are_attached(tmp_path):
    workspace = ws(tmp_path)
    s = spec(slides=[slide(notes="Remember to pause here.")])
    prs = load(workspace, generate_pptx(s, workspace))
    assert prs.slides[0].has_notes_slide
    assert "Remember to pause here." in prs.slides[0].notes_slide.notes_text_frame.text


def test_no_notes_slide_when_none_requested(tmp_path):
    workspace = ws(tmp_path)
    prs = load(workspace, generate_pptx(spec(), workspace))
    assert prs.slides[1].has_notes_slide is False


@pytest.mark.parametrize("theme", ["professional", "academic", "minimal", "modern", "corporate", "dark"])
def test_each_theme_renders_without_error(tmp_path, theme):
    workspace = ws(tmp_path)
    result = generate_pptx(spec(theme=theme), workspace)
    assert result.success, result.message


def test_slide_numbers_appear_on_non_title_slides(tmp_path):
    workspace = ws(tmp_path)
    s = spec(slides=[
        {"layout": "title", "title": "Cover"},
        slide(), slide(title="More"),
    ])
    prs = load(workspace, generate_pptx(s, workspace))
    assert "2 / 3" in all_text(prs.slides[1]) and "3 / 3" in all_text(prs.slides[2])
    assert "1 / 3" not in all_text(prs.slides[0])  # title slide carries no page number


def test_output_filename_is_slugified_for_safety(tmp_path):
    workspace = ws(tmp_path)
    result = generate_pptx(spec(output_filename="../../evil name!!"), workspace)
    assert result.success and result.filename == "evil-name.pptx"


def test_slide_count_limit_is_enforced(tmp_path):
    workspace = ws(tmp_path)
    s = spec(slides=[slide(title=f"S{i}") for i in range(5)])
    result = generate_pptx(s, workspace, max_slides=3)
    assert not result.success and "slide" in result.message and not workspace.list_files()


def test_oversized_file_is_rejected_by_workspace_limit(tmp_path):
    workspace = ws(tmp_path, max_file_size=100)
    result = generate_pptx(spec(), workspace)
    assert not result.success and "byte limit" in result.message
