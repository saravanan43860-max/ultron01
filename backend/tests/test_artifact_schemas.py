import pytest
from pydantic import ValidationError

from app.core.artifact_types import ArtifactType
from app.schemas.artifact import ArtifactCreate, ArtifactVersionCreate


@pytest.mark.parametrize("artifact_type", list(ArtifactType))
def test_artifact_schema_accepts_supported_types(artifact_type):
    artifact = ArtifactCreate(
        name="Generated output",
        artifact_type=artifact_type,
        location="exports/result.bin",
        metadata={"format": "application/octet-stream"},
    )
    assert artifact.artifact_type is artifact_type
    assert artifact.location == "exports/result.bin"


def test_artifact_schema_rejects_unknown_types_paths_and_oversized_metadata():
    with pytest.raises(ValidationError):
        ArtifactCreate(name="x", artifact_type="executable", location="out.bin")
    for location in ("../outside.pdf", "C:\\outside.pdf", "/outside.pdf", "a/../../outside.pdf"):
        with pytest.raises(ValidationError):
            ArtifactCreate(name="x", artifact_type="pdf", location=location)
    with pytest.raises(ValidationError, match="byte limit"):
        ArtifactCreate(name="x", artifact_type="pdf", location="file.pdf", metadata={"large": "x" * 20_000})


def test_artifact_version_schema_validates_relative_location_and_metadata():
    assert ArtifactVersionCreate(location=None, metadata={"revision": 2}).location is None
    with pytest.raises(ValidationError):
        ArtifactVersionCreate(location="../../outside.pdf")
    with pytest.raises(ValidationError, match="byte limit"):
        ArtifactVersionCreate(metadata={"large": "x" * 20_000})
