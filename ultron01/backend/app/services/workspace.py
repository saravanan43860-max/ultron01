"""Isolated per-website filesystem workspace. Every write is confined to storage/projects/<pid>/websites/<wid>/."""
from __future__ import annotations

import re
import uuid
from pathlib import Path, PurePosixPath

_SAFE_ID = re.compile(r"^[a-f0-9\-]{8,64}$")


class WorkspaceSecurityError(Exception):
    """Raised on any attempted path traversal or workspace escape. Never caught silently."""


class WorkspaceLimitError(Exception):
    """Raised when a write would exceed the configured file-count or file-size limit."""


def new_workspace_id() -> str:
    return uuid.uuid4().hex


def _validate_relative_path(relative: str) -> PurePosixPath:
    if not relative or relative.strip() != relative:
        raise WorkspaceSecurityError("Empty or malformed path.")
    normalized = relative.replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        raise WorkspaceSecurityError(f"Absolute paths are not allowed: {relative!r}")
    pure = PurePosixPath(normalized)
    if ".." in pure.parts or any(part in ("", ".") for part in pure.parts[:-1]):
        raise WorkspaceSecurityError(f"Path traversal is not allowed: {relative!r}")
    if any(part.strip() == "" for part in pure.parts):
        raise WorkspaceSecurityError(f"Malformed path: {relative!r}")
    return pure


class Workspace:
    """A single website's isolated directory. All paths are workspace-relative and traversal-checked."""

    def __init__(
        self, root: Path, project_id: uuid.UUID, workspace_id: str, *, max_files: int, max_file_size: int,
        category: str = "websites",
    ) -> None:
        if not _SAFE_ID.match(workspace_id):
            raise WorkspaceSecurityError(f"Invalid workspace id: {workspace_id!r}")
        self.project_id = project_id
        self.workspace_id = workspace_id
        self.max_files = max_files
        self.max_file_size = max_file_size
        self.category = category
        self.path = (root / str(project_id) / category / workspace_id).resolve()
        self._root = root.resolve()

    def ensure(self) -> None:
        self.path.mkdir(parents=True, exist_ok=True)

    def resolve(self, relative: str) -> Path:
        pure = _validate_relative_path(relative)
        candidate = (self.path / str(pure)).resolve()
        if self._root not in candidate.parents and candidate != self._root:
            raise WorkspaceSecurityError(f"Resolved path escapes the workspace root: {relative!r}")
        if self.path != candidate and self.path not in candidate.parents:
            raise WorkspaceSecurityError(f"Resolved path escapes the workspace: {relative!r}")
        return candidate

    def write_text(self, relative: str, content: str) -> Path:
        data = content.encode("utf-8")
        if len(data) > self.max_file_size:
            raise WorkspaceLimitError(f"{relative} is {len(data)} bytes, exceeding the {self.max_file_size} byte limit.")
        target = self.resolve(relative)
        if not target.exists() and self.count_files() >= self.max_files:
            raise WorkspaceLimitError(f"Workspace file limit ({self.max_files}) reached.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def write_bytes(self, relative: str, data: bytes) -> Path:
        if len(data) > self.max_file_size:
            raise WorkspaceLimitError(f"{relative} is {len(data)} bytes, exceeding the {self.max_file_size} byte limit.")
        target = self.resolve(relative)
        if not target.exists() and self.count_files() >= self.max_files:
            raise WorkspaceLimitError(f"Workspace file limit ({self.max_files}) reached.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return target

    def read_text(self, relative: str) -> str:
        return self.resolve(relative).read_text(encoding="utf-8")

    def exists(self, relative: str) -> bool:
        try:
            return self.resolve(relative).exists()
        except WorkspaceSecurityError:
            return False

    def list_files(self) -> list[str]:
        if not self.path.exists():
            return []
        return sorted(
            str(p.relative_to(self.path)).replace("\\", "/") for p in self.path.rglob("*") if p.is_file()
        )

    def count_files(self) -> int:
        return len(self.list_files()) if self.path.exists() else 0

    def total_size(self) -> int:
        return sum((self.path / f).stat().st_size for f in self.list_files()) if self.path.exists() else 0


class WorkspaceManager:
    def __init__(self, root: Path, *, max_files: int, max_file_size: int) -> None:
        self.root = Path(root)
        self.max_files = max_files
        self.max_file_size = max_file_size

    def create(self, project_id: uuid.UUID, category: str = "websites", *, max_files: int | None = None,
               max_file_size: int | None = None) -> Workspace:
        ws = Workspace(self.root, project_id, new_workspace_id(), max_files=max_files or self.max_files,
                        max_file_size=max_file_size or self.max_file_size, category=category)
        ws.ensure()
        return ws

    def open(self, project_id: uuid.UUID, workspace_id: str, category: str = "websites", *, max_files: int | None = None,
              max_file_size: int | None = None) -> Workspace:
        return Workspace(self.root, project_id, workspace_id, max_files=max_files or self.max_files,
                          max_file_size=max_file_size or self.max_file_size, category=category)
