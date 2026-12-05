import uuid

import openpyxl

from app.schemas.excel import ExcelSpecification
from app.services.excel_generator import generate_xlsx
from app.services.excel_validator import validate
from app.services.workspace import WorkspaceManager


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000).create(uuid.uuid4(), category="excel")


def spec(**sheet_over):
    sheet = {"name": "Sales", "headers": ["Month", "Amount"], "rows": [["Jan", "100"], ["Feb", "200"]], **sheet_over}
    return ExcelSpecification.model_validate({"title": "Report", "sheets": [sheet]})


def test_valid_workbook_passes(tmp_path):
    workspace, s = ws(tmp_path), spec()
    result = generate_xlsx(s, workspace)
    v = validate(result.filename, workspace, s)
    assert v.valid and v.issues == []


def test_valid_workbook_with_table_and_chart_passes(tmp_path):
    workspace = ws(tmp_path)
    s = spec(table={"name": "T1", "range": "A1:B3"},
             charts=[{"type": "bar", "title": "C", "categories_range": "A2:A3", "values_range": "B1:B3"}])
    result = generate_xlsx(s, workspace)
    assert validate(result.filename, workspace, s).valid


def test_missing_file_is_reported(tmp_path):
    v = validate("nope.xlsx", ws(tmp_path), spec())
    assert not v.valid and "does not exist" in v.issues[0].problem


def test_wrong_extension_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_text("report.csv", "a,b")
    v = validate("report.csv", workspace, spec())
    assert not v.valid and ".xlsx" in v.issues[0].problem


def test_empty_file_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_bytes("report.xlsx", b"")
    v = validate("report.xlsx", workspace, spec())
    assert not v.valid and "empty" in v.issues[0].problem


def test_file_that_is_not_a_workbook_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_bytes("report.xlsx", b"this is definitely not a spreadsheet")
    v = validate("report.xlsx", workspace, spec())
    assert not v.valid and "could not be opened" in v.issues[0].problem


def test_extension_alone_is_not_trusted(tmp_path):
    """A real ZIP with the right extension but no workbook inside must still fail."""
    import zipfile

    workspace = ws(tmp_path)
    with zipfile.ZipFile(workspace.resolve("fake.xlsx"), "w") as zf:
        zf.writestr("hello.txt", "not a workbook")
    v = validate("fake.xlsx", workspace, spec())
    assert not v.valid


def test_missing_worksheet_is_reported(tmp_path):
    workspace = ws(tmp_path)
    generated = spec()
    result = generate_xlsx(generated, workspace)
    expected = ExcelSpecification.model_validate({"title": "Report", "sheets": [
        {"name": "Sales", "headers": ["Month", "Amount"], "rows": []}, {"name": "Summary", "headers": ["A"], "rows": []},
    ]})
    v = validate(result.filename, workspace, expected)
    assert not v.valid and any("missing worksheet 'Summary'" in i.problem for i in v.issues)


def test_header_mismatch_is_reported(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(), workspace)
    v = validate(result.filename, workspace, spec(headers=["Month", "Revenue"], rows=[["Jan", "1"]]))
    assert not v.valid and any("headers do not match" in i.problem for i in v.issues)


def test_missing_table_is_reported(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(), workspace)  # generated WITHOUT a table
    v = validate(result.filename, workspace, spec(table={"name": "T1", "range": "A1:B3"}))
    assert not v.valid and any("missing its expected table" in i.problem for i in v.issues)


def test_missing_chart_is_reported(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(), workspace)  # generated WITHOUT a chart
    wants_chart = spec(charts=[{"type": "bar", "title": "C", "categories_range": "A2:A3", "values_range": "B1:B3"}])
    v = validate(result.filename, workspace, wants_chart)
    assert not v.valid and any("missing its expected chart" in i.problem for i in v.issues)


def test_workbook_saved_by_openpyxl_but_emptied_is_not_falsely_valid(tmp_path):
    workspace = ws(tmp_path)
    wb = openpyxl.Workbook()
    wb.save(workspace.resolve("blank.xlsx"))
    v = validate("blank.xlsx", workspace, spec())
    assert not v.valid
