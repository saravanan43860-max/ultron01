import pytest
from pydantic import ValidationError

from app.core.memory_types import MemoryType
from app.schemas.memory import MemoryCreate, MemoryUpdate, ProjectContextUpdate


@pytest.mark.parametrize("memory_type", list(MemoryType))
def test_memory_schema_accepts_each_controlled_type(memory_type):
    memory = MemoryCreate(memory_type=memory_type, content="A stored note.")
    assert memory.memory_type is memory_type


def test_memory_schema_rejects_unknown_type_and_blank_content():
    with pytest.raises(ValidationError):
        MemoryCreate(memory_type="arbitrary", content="A note.")
    with pytest.raises(ValidationError):
        MemoryCreate(memory_type=MemoryType.FACT, content="  ")


def test_memory_metadata_must_be_json_serializable_and_within_limit():
    with pytest.raises(ValidationError, match="not JSON-serializable"):
        MemoryCreate(memory_type=MemoryType.FACT, content="A note.", metadata={"value": object()})
    with pytest.raises(ValidationError, match="non-finite"):
        MemoryCreate(memory_type=MemoryType.FACT, content="A note.", metadata={"value": float("nan")})
    with pytest.raises(ValidationError, match="byte limit"):
        MemoryCreate(memory_type=MemoryType.FACT, content="A note.", metadata={"value": "x" * 20_000})


def test_memory_update_requires_valid_fields_and_rejects_null_required_values():
    with pytest.raises(ValidationError, match="at least one field"):
        MemoryUpdate()
    with pytest.raises(ValidationError, match="cannot be null"):
        MemoryUpdate(content=None)
    assert MemoryUpdate(importance=None).importance is None
    assert MemoryUpdate(conversation_id=None).conversation_id is None


def test_project_context_must_be_json_safe_and_within_limit():
    assert ProjectContextUpdate(context={"preferences": ["brief", "direct"]}).context["preferences"][0] == "brief"
    with pytest.raises(ValidationError, match="not JSON-serializable"):
        ProjectContextUpdate(context={"value": object()})
    with pytest.raises(ValidationError, match="byte limit"):
        ProjectContextUpdate(context={"value": "x" * 70_000})
