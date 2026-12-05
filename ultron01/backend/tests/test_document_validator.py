import uuid
import zipfile

from app.schemas.document import DocumentSpecification
from app.services.document_generator import generate_docx, generate_pdf
from app.services.document_validator import validate
from app.services.workspace import WorkspaceManager


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000).create(uuid.uuid4(), category="documents")


def spec():
    return DocumentSpecification.model_validate({"title": "Report", "sections": [{"heading": "A", "paragraphs": ["x"]}]})


def test_valid_pdf_passes(tmp_path):
    workspace = ws(tmp_path)
    result = generate_pdf(spec(), workspace)
    v = validate("pdf", result.filename, workspace)
    assert v.valid and v.issues == []


def test_valid_docx_passes(tmp_path):
    workspace = ws(tmp_path)
    result = generate_docx(spec(), workspace)
    v = validate("docx", result.filename, workspace)
    assert v.valid and v.issues == []


def test_missing_file_is_reported(tmp_path):
    v = validate("pdf", "does-not-exist.pdf", ws(tmp_path))
    assert not v.valid and "does not exist" in v.issues[0].problem


def test_wrong_extension_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_text("report.txt", "not a pdf")
    v = validate("pdf", "report.txt", workspace)
    assert not v.valid and ".pdf" in v.issues[0].problem


def test_corrupted_pdf_missing_header_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_bytes("report.pdf", b"this is not a pdf at all")
    v = validate("pdf", "report.pdf", workspace)
    assert not v.valid and any("header" in i.problem for i in v.issues)


def test_truncated_pdf_missing_trailer_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_bytes("report.pdf", b"%PDF-1.4\n" + b"x" * 100)  # no %%EOF
    v = validate("pdf", "report.pdf", workspace)
    assert not v.valid and any("trailer" in i.problem for i in v.issues)


def test_empty_pdf_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_bytes("report.pdf", b"")
    v = validate("pdf", "report.pdf", workspace)
    assert not v.valid and "empty" in v.issues[0].problem


def test_corrupted_docx_not_a_zip_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_bytes("report.docx", b"not a zip file")
    v = validate("docx", "report.docx", workspace)
    assert not v.valid and "ZIP" in v.issues[0].problem


def test_docx_missing_document_xml_is_reported(tmp_path):
    workspace = ws(tmp_path)
    zip_path = workspace.resolve("empty.docx")
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("hello.txt", "not a real docx")
    v = validate("docx", "empty.docx", workspace)
    assert not v.valid and "document.xml" in v.issues[0].problem


def test_empty_docx_file_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_bytes("report.docx", b"")
    v = validate("docx", "report.docx", workspace)
    assert not v.valid and "empty" in v.issues[0].problem
