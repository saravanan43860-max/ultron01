import pytest
from pydantic import ValidationError

from app.schemas.pptx import PresentationSpecification, SlideSpec


def slide(**over):
    base = {"layout": "title_content", "title": "Intro", "body": ["point one"]}
    base.update(over)
    return base


def spec(**over):
    base = {"title": "Deck", "slides": [slide()]}
    base.update(over)
    return base


def test_valid_specification():
    s = PresentationSpecification.model_validate(spec())
    assert s.title == "Deck" and s.theme == "professional" and s.slides[0].layout == "title_content"


def test_requires_at_least_one_slide():
    with pytest.raises(ValidationError):
        PresentationSpecification.model_validate(spec(slides=[]))


def test_rejects_more_than_one_hundred_slides():
    with pytest.raises(ValidationError):
        PresentationSpecification.model_validate(spec(slides=[slide() for _ in range(101)]))


@pytest.mark.parametrize("theme", ["professional", "academic", "minimal", "modern", "corporate", "dark"])
def test_all_six_themes_are_accepted(theme):
    assert PresentationSpecification.model_validate(spec(theme=theme)).theme == theme


def test_unknown_theme_rejected():
    with pytest.raises(ValidationError):
        PresentationSpecification.model_validate(spec(theme="neon"))


def test_title_layout_does_not_require_body():
    SlideSpec.model_validate({"layout": "title", "title": "T", "subtitle": "S"})


@pytest.mark.parametrize("layout,field", [
    ("table", "table"), ("chart", "chart"), ("diagram", "diagram_steps"),
    ("process", "diagram_steps"), ("timeline", "diagram_steps"), ("quote", "quote"),
])
def test_layouts_require_their_matching_content(layout, field):
    with pytest.raises(ValidationError):
        SlideSpec.model_validate({"layout": layout, "title": "x"})


def test_table_layout_valid_with_table_field():
    SlideSpec.model_validate({"layout": "table", "title": "x", "table": {"headers": ["A", "B"], "rows": [["1", "2"]]}})


def test_two_content_requires_a_column():
    with pytest.raises(ValidationError):
        SlideSpec.model_validate({"layout": "two_content", "title": "x"})
    SlideSpec.model_validate({"layout": "two_content", "title": "x", "left_column": ["a"]})


def test_table_rows_must_match_header_width():
    with pytest.raises(ValidationError):
        SlideSpec.model_validate({"layout": "table", "table": {"headers": ["A", "B"], "rows": [["1", "2", "3"]]}})


def test_chart_values_must_match_categories_length():
    with pytest.raises(ValidationError):
        SlideSpec.model_validate({
            "layout": "chart", "chart": {"type": "bar", "title": "C", "categories": ["Jan", "Feb"], "values": [1]}
        })


@pytest.mark.parametrize("chart_type", ["bar", "column", "line", "pie"])
def test_supported_chart_types(chart_type):
    s = SlideSpec.model_validate({
        "layout": "chart", "chart": {"type": chart_type, "title": "C", "categories": ["A"], "values": [1]}
    })
    assert s.chart.type == chart_type


def test_specification_round_trips_through_json():
    s = PresentationSpecification.model_validate(spec(slides=[
        slide(table={"headers": ["A"], "rows": [["1"]]}, layout="table"),
        {"layout": "diagram", "diagram_steps": [{"label": "Step 1"}, {"label": "Step 2"}]},
    ]))
    assert PresentationSpecification.model_validate_json(s.model_dump_json()) == s
