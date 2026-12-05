import uuid

import pytest

from app.services.workspace import WorkspaceLimitError, WorkspaceManager, WorkspaceSecurityError


@pytest.fixture
def manager(tmp_path):
    return WorkspaceManager(tmp_path, max_files=3, max_file_size=50)


def test_workspace_is_created_under_project_and_workspace_id(manager):
    pid = uuid.uuid4()
    ws = manager.create(pid)
    assert ws.path.exists()
    assert ws.path == (manager.root / str(pid) / "websites" / ws.workspace_id).resolve()


def test_write_and_read_round_trip(manager):
    ws = manager.create(uuid.uuid4())
    ws.write_text("index.html", "<html></html>")
    assert ws.read_text("index.html") == "<html></html>"
    assert ws.list_files() == ["index.html"]


def test_nested_paths_are_created(manager):
    ws = manager.create(uuid.uuid4())
    ws.write_text("src/App.jsx", "x")
    assert ws.exists("src/App.jsx")
    assert (ws.path / "src" / "App.jsx").is_file()


@pytest.mark.parametrize("bad", ["../escape.txt", "../../etc/passwd", "/etc/passwd", "C:\\Windows\\x", "a/../../b", "a/./../b"])
def test_path_traversal_is_rejected(manager, bad):
    ws = manager.create(uuid.uuid4())
    with pytest.raises(WorkspaceSecurityError):
        ws.write_text(bad, "x")
    with pytest.raises(WorkspaceSecurityError):
        ws.resolve(bad)


def test_two_workspaces_are_fully_isolated(manager):
    a, b = manager.create(uuid.uuid4()), manager.create(uuid.uuid4())
    a.write_text("index.html", "A")
    b.write_text("index.html", "B")
    assert a.read_text("index.html") == "A" and b.read_text("index.html") == "B"
    assert a.path != b.path


def test_opening_an_invalid_workspace_id_is_rejected(manager):
    with pytest.raises(WorkspaceSecurityError):
        manager.open(uuid.uuid4(), "../../etc")


def test_file_count_limit_is_enforced(manager):
    ws = manager.create(uuid.uuid4())  # max_files=3
    ws.write_text("a.txt", "1")
    ws.write_text("b.txt", "2")
    ws.write_text("c.txt", "3")
    with pytest.raises(WorkspaceLimitError):
        ws.write_text("d.txt", "4")
    assert ws.count_files() == 3


def test_file_size_limit_is_enforced(manager):
    ws = manager.create(uuid.uuid4())  # max_file_size=50
    with pytest.raises(WorkspaceLimitError):
        ws.write_text("big.txt", "x" * 100)
    assert not ws.exists("big.txt")


def test_overwriting_existing_file_does_not_count_against_file_limit(manager):
    ws = manager.create(uuid.uuid4())
    ws.write_text("a.txt", "1")
    ws.write_text("b.txt", "2")
    ws.write_text("c.txt", "3")
    ws.write_text("a.txt", "1-updated")  # already exists: must not be blocked by the 3-file cap
    assert ws.read_text("a.txt") == "1-updated" and ws.count_files() == 3
