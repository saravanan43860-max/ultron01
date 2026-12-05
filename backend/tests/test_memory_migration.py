from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_phase9a_migration_is_chained_to_phase8_head():
    backend_root = Path(__file__).resolve().parents[1]
    config = Config(str(backend_root / "alembic.ini"))
    config.set_main_option("script_location", str(backend_root / "alembic"))
    scripts = ScriptDirectory.from_config(config)

    heads = scripts.get_heads()
    assert heads == ["f3c8b19d6a24"]
    phase9a = scripts.get_revision("9a2f14c6d801")
    assert phase9a is not None
    assert phase9a.down_revision == "c7e4b1a9f302"
    assert scripts.get_revision(phase9a.down_revision) is not None
    phase9c = scripts.get_revision("d3a9c6f10b42")
    assert phase9c is not None
    assert phase9c.down_revision == "9a2f14c6d801"
    phase9e = scripts.get_revision("e1b7a4c93d20")
    assert phase9e is not None
    assert phase9e.down_revision == "d3a9c6f10b42"
    phase9f = scripts.get_revision("f3c8b19d6a24")
    assert phase9f is not None
    assert phase9f.down_revision == "e1b7a4c93d20"
