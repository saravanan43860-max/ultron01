import uuid
import zipfile

import openpyxl
import pytest

from app.schemas.excel import ExcelSpecification
from app.services.excel_generator import generate_xlsx
from app.services.workspace import WorkspaceManager


def ws(tmp_path, max_file_size=5_000_000):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=max_file_size).create(uuid.uuid4(), category="excel")


def sheet(**over):
    base = {
        "name": "Sales", "headers": ["Month", "Amount"],
        "rows": [["Jan", "100"], ["Feb", "250.5"], ["Total", "=SUM(B2:B3)"]],
    }
    base.update(over)
    return base


def spec(**over):
    base = {"title": "Sales Report", "sheets": [sheet()]}
    base.update(over)
    return ExcelSpecification.model_validate(base)


def load(workspace, result):
    return openpyxl.load_workbook(workspace.resolve(result.filename))


def test_creates_a_real_workbook(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(), workspace)
    assert result.success and result.filename == "sales-report.xlsx"
    path = workspace.resolve(result.filename)
    assert zipfile.is_zipfile(path)
    assert load(workspace, result).sheetnames == ["Sales"]


def test_default_blank_sheet_is_not_left_behind(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(), workspace)
    assert "Sheet" not in load(workspace, result).sheetnames


def test_headers_and_data_are_written(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(), workspace)
    sh = load(workspace, result)["Sales"]
    assert [c.value for c in sh[1]] == ["Month", "Amount"]
    assert sh["A2"].value == "Jan"


def test_numeric_strings_become_real_numbers(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(), workspace)
    sh = load(workspace, result)["Sales"]
    assert sh["B2"].value == 100 and isinstance(sh["B2"].value, int)
    assert sh["B3"].value == 250.5 and isinstance(sh["B3"].value, float)


def test_formulas_are_stored_as_formula_strings_not_evaluated(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(), workspace)
    sh = load(workspace, result)["Sales"]
    assert sh["B4"].value == "=SUM(B2:B3)"
    assert sh["B4"].data_type == "f"


@pytest.mark.parametrize("formula", ["=AVERAGE(B2:B3)", "=MIN(B2:B3)", "=MAX(B2:B3)", "=COUNT(B2:B3)", "=COUNTA(A2:A3)",
                                     "=IF(B2>100,\"high\",\"low\")", "=SUMIF(A2:A3,\"Jan\",B2:B3)", "=COUNTIF(A2:A3,\"Jan\")",
                                     "=ROUND(B3,0)"])
def test_common_formulas_are_preserved_verbatim(tmp_path, formula):
    workspace = ws(tmp_path)
    s = spec(sheets=[sheet(rows=[["Jan", "100"], ["Feb", "250"], ["Calc", formula]])])
    result = generate_xlsx(s, workspace)
    assert load(workspace, result)["Sales"]["B4"].value == formula


def test_multiple_sheets_with_cross_sheet_formula(tmp_path):
    workspace = ws(tmp_path)
    s = spec(sheets=[
        sheet(name="Sales"),
        {"name": "Summary", "headers": ["Metric", "Value"], "rows": [["Total sales", "=SUM(Sales!B2:B3)"]]},
    ])
    result = generate_xlsx(s, workspace)
    wb = load(workspace, result)
    assert wb.sheetnames == ["Sales", "Summary"]
    assert wb["Summary"]["B2"].value == "=SUM(Sales!B2:B3)"


def test_header_formatting_is_applied(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(), workspace)
    cell = load(workspace, result)["Sales"]["A1"]
    assert cell.font.bold is True and cell.fill.fgColor.rgb.endswith("2563EB")


def test_bold_header_can_be_disabled(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(sheets=[sheet(bold_header=False)]), workspace)
    assert load(workspace, result)["Sales"]["A1"].font.bold is not True


def test_number_formats_apply_to_data_rows_only(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(sheets=[sheet(number_formats={"B": "#,##0.00"})]), workspace)
    sh = load(workspace, result)["Sales"]
    assert sh["B2"].number_format == "#,##0.00"
    assert sh["B1"].number_format != "#,##0.00"


def test_column_widths(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(sheets=[sheet(column_widths={"A": 30, "B": 12})]), workspace)
    sh = load(workspace, result)["Sales"]
    assert sh.column_dimensions["A"].width == 30 and sh.column_dimensions["B"].width == 12


def test_freeze_panes(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(sheets=[sheet(freeze_panes="A2")]), workspace)
    assert load(workspace, result)["Sales"].freeze_panes == "A2"


def test_auto_filter(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(sheets=[sheet(auto_filter=True)]), workspace)
    assert load(workspace, result)["Sales"].auto_filter.ref == "A1:B4"


def test_merged_cells(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(sheets=[sheet(merged_ranges=["D1:F1"])]), workspace)
    assert "D1:F1" in [str(r) for r in load(workspace, result)["Sales"].merged_cells.ranges]


def test_real_excel_table_is_created(tmp_path):
    workspace = ws(tmp_path)
    s = spec(sheets=[sheet(table={"name": "Sales Table!", "range": "A1:B3"})])
    result = generate_xlsx(s, workspace)
    tables = load(workspace, result)["Sales"].tables
    assert len(tables) == 1 and list(tables.values())[0].displayName == "Sales_Table_"


@pytest.mark.parametrize("chart_type,cls", [("bar", "BarChart"), ("line", "LineChart"), ("pie", "PieChart")])
def test_real_chart_objects_are_created(tmp_path, chart_type, cls):
    workspace = ws(tmp_path)
    charts = [{"type": chart_type, "title": "Monthly", "categories_range": "A2:A3", "values_range": "B1:B3", "anchor": "D2"}]
    result = generate_xlsx(spec(sheets=[sheet(charts=charts)]), workspace)
    assert result.success, result.message
    sh = load(workspace, result)["Sales"]
    assert len(sh._charts) == 1 and type(sh._charts[0]).__name__ == cls


def test_sheet_name_is_truncated_consistently_to_31_chars(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(sheets=[sheet(name="A" * 31)]), workspace)
    assert load(workspace, result).sheetnames == ["A" * 31]


def test_output_filename_is_slugified_for_safety(tmp_path):
    workspace = ws(tmp_path)
    result = generate_xlsx(spec(output_filename="../../evil name!!"), workspace)
    assert result.success and result.filename == "evil-name.xlsx"


def test_sheet_limit_is_enforced(tmp_path):
    workspace = ws(tmp_path)
    s = spec(sheets=[sheet(name=f"S{i}") for i in range(5)])
    result = generate_xlsx(s, workspace, max_sheets=3)
    assert not result.success and "sheet" in result.message and not workspace.list_files()


def test_row_limit_is_enforced(tmp_path):
    workspace = ws(tmp_path)
    s = spec(sheets=[sheet(rows=[["a", "1"]] * 10)])
    result = generate_xlsx(s, workspace, max_rows=5)
    assert not result.success and "row" in result.message


def test_column_limit_is_enforced(tmp_path):
    workspace = ws(tmp_path)
    s = spec(sheets=[{"name": "Wide", "headers": [f"C{i}" for i in range(10)], "rows": []}])
    result = generate_xlsx(s, workspace, max_columns=5)
    assert not result.success and "column" in result.message


def test_total_cell_limit_is_enforced(tmp_path):
    workspace = ws(tmp_path)
    s = spec(sheets=[sheet(rows=[["a", "1"]] * 100)])
    result = generate_xlsx(s, workspace, max_cells=50)
    assert not result.success and "cell" in result.message


def test_oversized_file_is_rejected_by_workspace_limit(tmp_path):
    workspace = ws(tmp_path, max_file_size=100)
    result = generate_xlsx(spec(), workspace)
    assert not result.success and "byte limit" in result.message


def test_invalid_cell_range_in_chart_fails_cleanly_not_with_a_crash(tmp_path):
    workspace = ws(tmp_path)
    charts = [{"type": "bar", "title": "Bad", "categories_range": "not-a-range", "values_range": "also-bad"}]
    result = generate_xlsx(spec(sheets=[sheet(charts=charts)]), workspace)
    assert not result.success and "Excel rendering failed" in result.message
