import uuid

import pytest
from sqlalchemy import select

from app.core.artifact_types import ArtifactType
from app.core.errors import InvalidRequestError, NotFoundError
from app.models import Artifact, ArtifactVersion
from app.repositories.artifact_repo import ArtifactRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.artifact import ArtifactCreate, ArtifactVersionCreate
from app.services.artifact_service import ArtifactService
from app.services.workspace import WorkspaceManager, WorkspaceSecurityError


def _service(session, tmp_path):
    return ArtifactService(
        session,
        WorkspaceManager(tmp_path, max_files=20, max_file_size=1_000_000),
    )


async def _project(factory, name="Artifact project"):
    async with factory() as session:
        return await ProjectRepository(session).create(name, "general")


async def test_repository_creates_and_lists_project_scoped_artifact_versions(db_factory, tmp_path):
    project = await _project(db_factory)
    other = await _project(db_factory, "Other")
    async with db_factory() as session:
        artifact, initial = await ArtifactRepository(session).create(
            project_id=project.id,
            name="Report",
            artifact_type=ArtifactType.PDF,
            workspace_id=uuid.uuid4().hex,
            location="versions/1/report.pdf",
            metadata={"origin": "test"},
        )
        assert initial.version_number == 1
        assert (await ArtifactRepository(session).get_for_project(project.id, artifact.id)).id == artifact.id
        assert await ArtifactRepository(session).get_for_project(other.id, artifact.id) is None
        assert [row.id for row in await ArtifactRepository(session).list_for_project(project.id)] == [artifact.id]
        assert await ArtifactRepository(session).list_for_project(other.id) == []
        assert await session.scalar(select(ArtifactVersion).where(ArtifactVersion.artifact_id == artifact.id)) == initial


async def test_service_artifact_versioning_and_project_isolation(db_factory, tmp_path):
    project = await _project(db_factory, "First")
    other = await _project(db_factory, "Second")
    async with db_factory() as session:
        service = _service(session, tmp_path)
        artifact = await service.create(
            project.id,
            ArtifactCreate(name="Sales report", artifact_type=ArtifactType.XLSX, location="sales.xlsx"),
        )
        first = await service.latest_version(project.id, artifact.id)
        assert first.version_number == 1
        assert first.location == "versions/1/sales.xlsx"
        assert artifact.location == first.location

        second = await service.create_version(
            project.id,
            artifact.id,
            ArtifactVersionCreate(location="sales-final.xlsx", metadata={"change": "finalized"}),
        )
        assert second.version_number == 2
        assert second.location == "versions/2/sales-final.xlsx"
        assert (await service.latest_version(project.id, artifact.id)).id == second.id
        assert [version.version_number for version in await service.list_versions(project.id, artifact.id)] == [1, 2]
        assert (await service.get_version(project.id, artifact.id, first.id)).id == first.id

        with pytest.raises(NotFoundError, match="Artifact not found"):
            await service.get(other.id, artifact.id)
        with pytest.raises(NotFoundError, match="Artifact not found"):
            await service.list_versions(other.id, artifact.id)
        with pytest.raises(NotFoundError, match="Artifact version not found"):
            await service.get_version(project.id, artifact.id, uuid.uuid4())
        with pytest.raises(NotFoundError, match="Artifact not found"):
            await service.get_version(other.id, artifact.id, first.id)

        workspace = service.workspaces.open(project.id, artifact.workspace_id, category="artifacts")
        assert workspace.path.is_dir()
        assert workspace.path == (tmp_path / str(project.id) / "artifacts" / artifact.workspace_id).resolve()


async def test_service_rejects_invalid_project_and_metadata(db_factory, tmp_path):
    async with db_factory() as session:
        service = _service(session, tmp_path)
        with pytest.raises(NotFoundError, match="Project not found"):
            await service.list_for_project(uuid.uuid4())

    project = await _project(db_factory)
    async with db_factory() as session:
        service = _service(session, tmp_path)
        with pytest.raises(InvalidRequestError, match="byte limit"):
            service._safe_metadata({"large": "x" * 20_000})


async def test_service_refuses_traversal_even_if_validation_is_bypassed(db_factory, tmp_path):
    project = await _project(db_factory)
    async with db_factory() as session:
        service = _service(session, tmp_path)
        with pytest.raises(WorkspaceSecurityError):
            service.workspaces.open(project.id, uuid.uuid4().hex, category="artifacts").resolve("../../outside")
        with pytest.raises(InvalidRequestError, match="safe workspace-relative"):
            service._safe_relative_location("../outside.pdf")
