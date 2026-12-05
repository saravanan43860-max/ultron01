import importlib
import inspect
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_phase9_migrations_form_a_single_chain():
    backend_root = Path(__file__).resolve().parents[1]
    config = Config(str(backend_root / "alembic.ini"))
    config.set_main_option("script_location", str(backend_root / "alembic"))
    scripts = ScriptDirectory.from_config(config)
    assert scripts.get_heads() == ["f3c8b19d6a24"]
    phase9c = scripts.get_revision("d3a9c6f10b42")
    assert phase9c is not None
    assert phase9c.down_revision == "9a2f14c6d801"
    assert scripts.get_revision(phase9c.down_revision) is not None
    phase9e = scripts.get_revision("e1b7a4c93d20")
    assert phase9e is not None
    assert phase9e.down_revision == "d3a9c6f10b42"
    phase9f = scripts.get_revision("f3c8b19d6a24")
    assert phase9f is not None
    assert phase9f.down_revision == "e1b7a4c93d20"


def test_chat_repo_deferred_annotations_regression_is_preserved():
    module = importlib.import_module("app.repositories.chat_repo")
    source_lines = [line.strip() for line in inspect.getsource(module).splitlines() if line.strip()]
    assert source_lines[0] == "from __future__ import annotations"
    assert callable(module.MessageRepository.recent)
