import uuid

from app.services.website_validator import validate
from app.services.workspace import WorkspaceManager


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=60, max_file_size=300_000).create(uuid.uuid4())


def test_valid_static_site_passes(tmp_path):
    w = ws(tmp_path)
    w.write_text("index.html", "<html><body>hi</body></html>")
    w.write_text("styles.css", "body{}")
    w.write_text("script.js", "console.log(1)")
    result = validate("static", w)
    assert result.valid and result.issues == []


def test_missing_required_file_is_reported(tmp_path):
    w = ws(tmp_path)
    w.write_text("styles.css", "body{}")
    result = validate("static", w)
    assert not result.valid
    assert any(i.path == "index.html" and "missing" in i.problem for i in result.issues)


def test_empty_file_is_reported(tmp_path):
    w = ws(tmp_path)
    w.write_text("index.html", "<html></html>")
    w.write_text("styles.css", "")
    w.write_text("script.js", "x")
    result = validate("static", w)
    assert not result.valid and any(i.path == "styles.css" for i in result.issues)


def test_malformed_html_is_reported(tmp_path):
    w = ws(tmp_path)
    w.write_text("index.html", "not html at all")
    w.write_text("styles.css", "x")
    w.write_text("script.js", "x")
    result = validate("static", w)
    assert not result.valid and any("html" in i.problem for i in result.issues if i.path == "index.html")


def test_invalid_json_is_reported_for_react(tmp_path):
    w = ws(tmp_path)
    for f in ("index.html", "src/main.jsx", "src/App.jsx"):
        w.write_text(f, "<html></html>" if f == "index.html" else "x")
    w.write_text("package.json", "{not valid json")
    result = validate("react", w)
    assert not result.valid and any(i.path == "package.json" and "JSON" in i.problem for i in result.issues)


def test_valid_json_passes(tmp_path):
    w = ws(tmp_path)
    for f in ("index.html", "src/main.jsx", "src/App.jsx"):
        w.write_text(f, "<html></html>" if f == "index.html" else "x")
    w.write_text("package.json", '{"name": "ok"}')
    assert validate("react", w).valid
