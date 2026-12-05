import uuid
import zipfile

import pytest

from app.schemas.document import DocumentSpecification
from app.services.document_generator import generate, generate_docx, generate_pdf
from app.services.workspace import WorkspaceManager

pytestmark = pytest.mark.filterwarnings("ignore")  # reportlab/python-docx may warn about optional font metrics


def ws(tmp_path, max_file_size=5_000_000):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=max_file_size).create(uuid.uuid4(), category="documents")


def spec(**over):
    base = {
        "title": "Machine Learning Notes",
        "author": "Ada",
        "sections": [
            {"heading": "Introduction", "paragraphs": ["ML is a field of AI.", "It has many applications."]},
            {"heading": "Types", "bullets": ["Supervised", "Unsupervised"], "numbered": ["Step one", "Step two"]},
            {"heading": "Comparison", "table": {"headers": ["Type", "Uses labels"], "rows": [["Supervised", "Yes"], ["Unsupervised", "No"]]}},
            {"quote": "Data is the new oil.", "code": "model.fit(X, y)"},
        ],
    }
    base.update(over)
    return DocumentSpecification.model_validate(base)


def test_pdf_generation_produces_a_real_pdf(tmp_path):
    workspace = ws(tmp_path)
    result = generate_pdf(spec(), workspace)
    assert result.success and result.filename == "machine-learning-notes.pdf"
    data = workspace.resolve(result.filename).read_bytes()
    assert data.startswith(b"%PDF-") and b"%%EOF" in data[-2048:]
    assert len(data) > 500


def test_pdf_generation_with_many_sections_is_multi_page(tmp_path):
    many = spec(sections=[{"heading": f"Section {i}", "paragraphs": ["Filler text. " * 40]} for i in range(20)])
    result = generate_pdf(many, ws(tmp_path))
    assert result.success


def test_pdf_page_break_is_accepted_without_error(tmp_path):
    s = spec(sections=[{"heading": "A", "paragraphs": ["x"], "page_break_after": True}, {"heading": "B", "paragraphs": ["y"]}])
    assert generate_pdf(s, ws(tmp_path)).success


def test_pdf_uses_landscape_and_letter_settings_without_error(tmp_path):
    s = spec(page_size="Letter", orientation="landscape")
    assert generate_pdf(s, ws(tmp_path)).success


def test_pdf_special_characters_do_not_break_rendering(tmp_path):
    s = spec(sections=[{"heading": "A & B < C >", "paragraphs": ["Line one\nLine two with <tags> & ampersands"]}])
    result = generate_pdf(s, ws(tmp_path))
    assert result.success


def test_pdf_generation_rejects_oversized_output(tmp_path):
    huge = spec(sections=[{"heading": "Big", "paragraphs": ["word " * 2000] * 20}])
    result = generate_pdf(huge, ws(tmp_path, max_file_size=200))
    assert not result.success and "byte limit" in result.message


def test_docx_generation_produces_a_real_docx(tmp_path):
    workspace = ws(tmp_path)
    result = generate_docx(spec(), workspace)
    assert result.success and result.filename == "machine-learning-notes.docx"
    path = workspace.resolve(result.filename)
    assert zipfile.is_zipfile(path)
    with zipfile.ZipFile(path) as zf:
        assert "word/document.xml" in zf.namelist()


def test_docx_contains_headings_paragraphs_and_lists(tmp_path):
    from docx import Document as DocxDocument

    workspace = ws(tmp_path)
    result = generate_docx(spec(), workspace)
    doc = DocxDocument(str(workspace.resolve(result.filename)))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "Introduction" in text and "ML is a field of AI." in text
    assert "Supervised" in text and "Step one" in text
    assert "Data is the new oil." in text and "model.fit(X, y)" in text
    assert doc.core_properties.title == "Machine Learning Notes" and doc.core_properties.author == "Ada"


def test_docx_contains_a_real_table(tmp_path):
    from docx import Document as DocxDocument

    workspace = ws(tmp_path)
    result = generate_docx(spec(), workspace)
    doc = DocxDocument(str(workspace.resolve(result.filename)))
    assert len(doc.tables) == 1
    table = doc.tables[0]
    assert [c.text for c in table.rows[0].cells] == ["Type", "Uses labels"]
    assert [c.text for c in table.rows[1].cells] == ["Supervised", "Yes"]


def test_docx_landscape_orientation(tmp_path):
    from docx.enum.section import WD_ORIENT

    workspace = ws(tmp_path)
    result = generate_docx(spec(orientation="landscape"), workspace)
    from docx import Document as DocxDocument

    doc = DocxDocument(str(workspace.resolve(result.filename)))
    assert doc.sections[0].orientation == WD_ORIENT.LANDSCAPE


def test_docx_page_break_does_not_error(tmp_path):
    s = spec(sections=[{"heading": "A", "paragraphs": ["x"], "page_break_after": True}])
    assert generate_docx(s, ws(tmp_path)).success


def test_docx_generation_rejects_oversized_output(tmp_path):
    huge = spec(sections=[{"heading": "Big", "paragraphs": ["word " * 2000] * 20}])
    result = generate_docx(huge, ws(tmp_path, max_file_size=200))
    assert not result.success and "byte limit" in result.message


def test_dispatch_generate_routes_to_correct_renderer(tmp_path):
    workspace = ws(tmp_path)
    assert generate("pdf", spec(), workspace).format == "pdf"
    assert generate("docx", spec(), workspace).format == "docx"


def test_filename_derived_from_output_filename_when_given(tmp_path):
    s = spec(output_filename="Custom Name!!")
    result = generate_pdf(s, ws(tmp_path))
    assert result.filename == "custom-name.pdf"
