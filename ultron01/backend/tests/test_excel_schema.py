import pytest
from pydantic import ValidationError

from app.schemas.excel import ExcelSpecification, WorksheetSpec


def sheet(**over):
    return {"name": "Sales", "headers": ["Month", "Amount"], "rows": [["Jan", "100"]], **over}


def spec(**over):
    return {"title": "Report", "sheets": [sheet()], **over}


def test_valid_specification():
    s = ExcelSpecification.model_validate(spec())
    assert s.title == "Report" and s.sheets[0].name == "Sales" and s.sheets[0].bold_header is True


def test_requires_at_least_one_sheet():
    with pytest.raises(ValidationError):
        ExcelSpecification.model_validate(spec(sheets=[]))


def test_rejects_more_than_twenty_sheets():
    with pytest.raises(ValidationError):
        ExcelSpecification.model_validate(spec(sheets=[sheet(name=f"S{i}") for i in range(21)]))


def test_sheet_name_over_31_characters_rejected():
    with pytest.raises(ValidationError):
        WorksheetSpec.model_validate(sheet(name="x" * 32))


def test_duplicate_sheet_names_rejected():
    with pytest.raises(ValidationError):
        ExcelSpecification.model_validate(spec(sheets=[sheet(name="Sales"), sheet(name="Sales")]))


def test_rows_must_match_header_width():
    with pytest.raises(ValidationError):
        WorksheetSpec.model_validate(sheet(rows=[["Jan", "100", "extra"]]))


def test_rows_must_be_rectangular_without_headers():
    with pytest.raises(ValidationError):
        WorksheetSpec.model_validate({"name": "S", "rows": [["a", "b"], ["c"]]})


def test_sheet_without_headers_is_valid():
    WorksheetSpec.model_validate({"name": "S", "rows": [["a", "b"], ["c", "d"]]})


@pytest.mark.parametrize("chart_type", ["bar", "line", "pie"])
def test_supported_chart_types(chart_type):
    s = sheet(charts=[{"type": chart_type, "title": "T", "categories_range": "A2:A3", "values_range": "B1:B3"}])
    assert WorksheetSpec.model_validate(s).charts[0].type == chart_type


def test_unsupported_chart_type_rejected():
    with pytest.raises(ValidationError):
        WorksheetSpec.model_validate(sheet(charts=[{"type": "radar", "title": "T", "categories_range": "A2:A3", "values_range": "B1:B3"}]))


def test_specification_round_trips_through_json():
    s = ExcelSpecification.model_validate(spec(sheets=[sheet(
        table={"name": "SalesTable", "range": "A1:B2"}, freeze_panes="A2", auto_filter=True,
        number_formats={"B": "#,##0.00"}, merged_ranges=["D1:E1"],
    )]))
    assert ExcelSpecification.model_validate_json(s.model_dump_json()) == s
