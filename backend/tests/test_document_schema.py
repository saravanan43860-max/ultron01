import pytest
from pydantic import ValidationError

from app.schemas.document import DocumentSection, DocumentSpecification, TableSpec


def section(**over):
    return {"heading": "Intro", "paragraphs": ["hello"], **over}


def spec(**over):
    return {"title": "Notes", "sections": [section()], **over}


def test_valid_specification():
    s = DocumentSpecification.model_validate(spec())
    assert s.title == "Notes" and s.sections[0].heading == "Intro" and s.formats == ["pdf"]


def test_specification_requires_at_least_one_section():
    with pytest.raises(ValidationError):
        DocumentSpecification.model_validate(spec(sections=[]))


def test_specification_rejects_more_than_fifty_sections():
    with pytest.raises(ValidationError):
        DocumentSpecification.model_validate(spec(sections=[section() for _ in range(51)]))


def test_section_must_have_some_content():
    with pytest.raises(ValidationError):
        DocumentSection.model_validate({"heading": None, "paragraphs": [], "bullets": [], "numbered": []})


def test_section_with_only_a_heading_is_valid():
    DocumentSection.model_validate({"heading": "Just a heading"})


@pytest.mark.parametrize("kind", ["bullets", "numbered", "paragraphs"])
def test_section_valid_with_only_one_content_kind(kind):
    DocumentSection.model_validate({kind: ["one item"]})


def test_table_rows_must_match_header_width():
    with pytest.raises(ValidationError):
        TableSpec.model_validate({"headers": ["A", "B"], "rows": [["1", "2", "3"]]})


def test_table_valid_when_rows_match_headers():
    t = TableSpec.model_validate({"headers": ["A", "B"], "rows": [["1", "2"], ["3", "4"]]})
    assert len(t.rows) == 2


def test_specification_round_trips_through_json():
    s = DocumentSpecification.model_validate(spec(sections=[
        section(table={"headers": ["A", "B"], "rows": [["1", "2"]]}, quote="a quote", code="print(1)")
    ]))
    restored = DocumentSpecification.model_validate_json(s.model_dump_json())
    assert restored == s


def test_page_size_and_orientation_defaults():
    s = DocumentSpecification.model_validate(spec())
    assert s.page_size == "A4" and s.orientation == "portrait"


def test_invalid_page_size_rejected():
    with pytest.raises(ValidationError):
        DocumentSpecification.model_validate(spec(page_size="Legal"))


def test_output_filename_and_formats_are_optional_but_typed():
    s = DocumentSpecification.model_validate(spec(formats=["pdf", "docx"], output_filename="my-report"))
    assert s.formats == ["pdf", "docx"] and s.output_filename == "my-report"


def test_invalid_format_rejected():
    with pytest.raises(ValidationError):
        DocumentSpecification.model_validate(spec(formats=["xlsx"]))
