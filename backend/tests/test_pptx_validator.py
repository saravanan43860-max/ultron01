import uuid

from pptx import Presentation as PptxDocument

from app.schemas.pptx import PresentationSpecification
from app.services.pptx_generator import generate_pptx
from app.services.pptx_validator import validate
from app.services.workspace import WorkspaceManager


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=20_000_000).create(uuid.uuid4(), category="presentations")


def spec(**slides_over):
    slides = slides_over.get("slides") or [{"layout": "title", "title": "Deck"}, {"layout": "title_content", "title": "Points", "body": ["a"]}]
    return PresentationSpecification.model_validate({"title": "Deck", "slides": slides})


def test_valid_presentation_passes(tmp_path):
    workspace, s = ws(tmp_path), spec()
    result = generate_pptx(s, workspace)
    v = validate(result.filename, workspace, s)
    assert v.valid and v.issues == []


def test_valid_presentation_with_table_and_chart_passes(tmp_path):
    workspace = ws(tmp_path)
    s = spec(slides=[
        {"layout": "table", "title": "T", "table": {"headers": ["A"], "rows": [["1"]]}},
        {"layout": "chart", "title": "C", "chart": {"type": "bar", "title": "C", "categories": ["A"], "values": [1]}},
    ])
    result = generate_pptx(s, workspace)
    assert validate(result.filename, workspace, s).valid


def test_missing_file_is_reported(tmp_path):
    v = validate("nope.pptx", ws(tmp_path), spec())
    assert not v.valid and "does not exist" in v.issues[0].problem


def test_wrong_extension_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_text("deck.odp", "x")
    v = validate("deck.odp", workspace, spec())
    assert not v.valid and ".pptx" in v.issues[0].problem


def test_empty_file_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_bytes("deck.pptx", b"")
    v = validate("deck.pptx", workspace, spec())
    assert not v.valid and "empty" in v.issues[0].problem


def test_file_that_is_not_a_presentation_is_reported(tmp_path):
    workspace = ws(tmp_path)
    workspace.write_bytes("deck.pptx", b"this is definitely not a presentation")
    v = validate("deck.pptx", workspace, spec())
    assert not v.valid and "could not be opened" in v.issues[0].problem


def test_zip_without_presentation_structure_is_reported(tmp_path):
    import zipfile

    workspace = ws(tmp_path)
    with zipfile.ZipFile(workspace.resolve("fake.pptx"), "w") as zf:
        zf.writestr("hello.txt", "not a deck")
    v = validate("fake.pptx", workspace, spec())
    assert not v.valid


def test_slide_count_mismatch_is_reported(tmp_path):
    workspace = ws(tmp_path)
    generated = spec()  # 2 slides
    result = generate_pptx(generated, workspace)
    expected = spec(slides=[{"layout": "title", "title": "Deck"}])  # expects only 1
    v = validate(result.filename, workspace, expected)
    assert not v.valid and any("expected 1 slide" in i.problem for i in v.issues)


def test_missing_table_is_reported(tmp_path):
    workspace = ws(tmp_path)
    no_table = spec(slides=[{"layout": "title_content", "title": "X", "body": ["a"]}])
    result = generate_pptx(no_table, workspace)
    wants_table = spec(slides=[{"layout": "table", "title": "X", "table": {"headers": ["A"], "rows": [["1"]]}}])
    v = validate(result.filename, workspace, wants_table)
    assert not v.valid and any("missing its expected table" in i.problem for i in v.issues)


def test_missing_chart_is_reported(tmp_path):
    workspace = ws(tmp_path)
    no_chart = spec(slides=[{"layout": "title_content", "title": "X", "body": ["a"]}])
    result = generate_pptx(no_chart, workspace)
    wants_chart = spec(slides=[{"layout": "chart", "title": "X", "chart": {"type": "bar", "title": "C", "categories": ["A"], "values": [1]}}])
    v = validate(result.filename, workspace, wants_chart)
    assert not v.valid and any("missing its expected chart" in i.problem for i in v.issues)


def test_missing_title_text_is_reported(tmp_path):
    workspace = ws(tmp_path)
    s = spec()
    result = generate_pptx(s, workspace)
    expected = spec(slides=[{"layout": "title", "title": "Something Completely Different"}, {"layout": "title_content", "title": "Points", "body": ["a"]}])
    v = validate(result.filename, workspace, expected)
    assert not v.valid and any("missing its expected title" in i.problem for i in v.issues)


def test_blank_presentation_saved_by_python_pptx_is_not_falsely_valid(tmp_path):
    workspace = ws(tmp_path)
    prs = PptxDocument()
    prs.save(str(workspace.resolve("blank.pptx")))
    v = validate("blank.pptx", workspace, spec())
    assert not v.valid
