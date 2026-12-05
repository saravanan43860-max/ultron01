import uuid

import pytest

from app.schemas.excel import ExcelSpecification
from app.services.excel_generator import ExcelFormulaError, generate_xlsx, validate_formula
from app.services.workspace import WorkspaceManager


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000).create(uuid.uuid4(), category="excel")


@pytest.mark.parametrize("formula", [
    "=SUM(B2:B10)", "=AVERAGE(B2:B10)", '=IF(A1>1,"high","low")', "=SUMIF(A2:A9,\"Jan\",B2:B9)",
    "=ROUND(AVERAGE(B2:B9),2)", "=VLOOKUP(A2,Sheet2!A:B,2,FALSE)", "=SUM(Sales!B2:B3)",
])
def test_common_business_formulas_are_accepted(formula):
    validate_formula(formula)  # must not raise


@pytest.mark.parametrize("formula,fragment", [
    ('=HYPERLINK("http://evil.example")', "HYPERLINK"),
    ('=WEBSERVICE("http://evil.example")', "WEBSERVICE"),
    ('=EXEC("calc.exe")', "EXEC"),
    ("=cmd|' /C calc'!A0", "DDE"),
    ("='C:\\Users\\x\\[secrets.xlsx]Sheet1'!A1", "external workbook"),
    ("=SUM(" + "1," * 600 + "1)", "1000 characters"),
])
def test_dangerous_or_unsupported_formulas_are_rejected(formula, fragment):
    with pytest.raises(ExcelFormulaError, match=fragment):
        validate_formula(formula)


def test_string_literals_containing_brackets_or_pipes_are_not_falsely_rejected():
    validate_formula('=IF(A1="[urgent]|high",1,0)')  # the bracket/pipe are inside a quoted string, not syntax


def test_generator_rejects_a_disallowed_function_end_to_end(tmp_path):
    spec = ExcelSpecification.model_validate({
        "title": "Bad", "sheets": [{"name": "S", "headers": ["A"], "rows": [["=WEBSERVICE(\"http://x\")"]]}],
    })
    result = generate_xlsx(spec, ws(tmp_path))
    assert not result.success and "WEBSERVICE" in result.message
    assert ws(tmp_path).list_files() == []  # nothing written for the failed attempt either


def test_generator_rejects_a_dangerous_header_formula(tmp_path):
    spec = ExcelSpecification.model_validate({
        "title": "Bad", "sheets": [{"name": "S", "headers": ["=EXEC(\"x\")"], "rows": [["1"]]}],
    })
    result = generate_xlsx(spec, ws(tmp_path))
    assert not result.success and "EXEC" in result.message


def test_error_message_identifies_the_offending_cell(tmp_path):
    spec = ExcelSpecification.model_validate({
        "title": "Bad", "sheets": [{"name": "S", "headers": ["A", "B"], "rows": [["1", "2"], ["3", '=EXEC("x")']]}],
    })
    result = generate_xlsx(spec, ws(tmp_path))
    assert not result.success and "B3" in result.message
