"""Isolated per-website filesystem workspace. Every write is confined to storage/projects/<pid>/websites/<wid>/."""
from __future__ import annotations

import os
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
        raise WorkspaceSecurityError("Absolute paths are not allowed.")
    parts = normalized.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise WorkspaceSecurityError("Path traversal or malformed path is not allowed.")
    if any(
        re.search(r'[<>:"|?*\x00-\x1f]', part)
        or part.endswith((" ", "."))
        or re.match(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", part, re.IGNORECASE)
        for part in parts
    ):
        raise WorkspaceSecurityError("Path contains an unsafe filename.")
    pure = PurePosixPath(*parts)
    return pure


def validate_relative_path(relative: str) -> PurePosixPath:
    """Validate and normalize an untrusted workspace-relative path."""
    return _validate_relative_path(relative)


class Workspace:
    """A single website's isolated directory. All paths are workspace-relative and traversal-checked."""

    def __init__(
        self, root: Path, project_id: uuid.UUID, workspace_id: str, *, max_files: int, max_file_size: int,
        category: str = "websites",
    ) -> None:
        if not _SAFE_ID.match(workspace_id):
            raise WorkspaceSecurityError(f"Invalid workspace id: {workspace_id!r}")
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", category):
            raise WorkspaceSecurityError(f"Invalid workspace category: {category!r}")
        self.project_id = project_id
        self.workspace_id = workspace_id
        self.max_files = max_files
        self.max_file_size = max_file_size
        self.category = category
        self._root = root.resolve()
        project_path = self._root / str(project_id)
        category_path = project_path / category
        workspace_path = category_path / workspace_id
        if any(path.is_symlink() for path in (project_path, category_path, workspace_path)):
            raise WorkspaceSecurityError("Workspace path components must not be symbolic links.")
        self.path = workspace_path.resolve()
        if self.path != workspace_path or self._root not in self.path.parents:
            raise WorkspaceSecurityError("Workspace path escapes the configured root.")

    def ensure(self) -> None:
        self.path.mkdir(parents=True, exist_ok=True)

    def resolve(self, relative: str) -> Path:
        pure = _validate_relative_path(relative)
        current = self.path
        if current.is_symlink():
            raise WorkspaceSecurityError("Workspace path must not be a symbolic link.")
        for part in pure.parts:
            current = current / part
            if current.is_symlink():
                raise WorkspaceSecurityError("Symbolic links are not allowed in workspace paths.")
        candidate = (self.path / str(pure)).resolve()
        if self._root not in candidate.parents and candidate != self._root:
            raise WorkspaceSecurityError("Resolved path escapes the workspace root.")
        if self.path != candidate and self.path not in candidate.parents:
            raise WorkspaceSecurityError("Resolved path escapes the workspace.")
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
        files: list[str] = []
        for current_root, dirs, filenames in os.walk(self.path, followlinks=False):
            current = Path(current_root)
            linked_dirs = [name for name in dirs if (current / name).is_symlink()]
            linked_files = [name for name in filenames if (current / name).is_symlink()]
            if linked_dirs or linked_files:
                raise WorkspaceSecurityError("Symbolic links are not allowed in workspace contents.")
            files.extend(
                str((current / name).relative_to(self.path)).replace("\\", "/")
                for name in filenames
                if (current / name).is_file()
            )
        return sorted(files)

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
