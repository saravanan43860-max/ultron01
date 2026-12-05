"""Safe ZIP export: packages only the given workspace directory, nothing else on disk."""
from __future__ import annotations

import zipfile
from pathlib import Path

from app.schemas.website import ExportResult
from app.services.workspace import Workspace


def export_zip(ws: Workspace, destination_dir: Path) -> ExportResult:
    files = ws.list_files()
    if not files:
        return ExportResult(success=False, message="The website has no files to export.")
    destination_dir.mkdir(parents=True, exist_ok=True)
    zip_path = destination_dir / f"{ws.workspace_id}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in files:
            zf.write(ws.resolve(rel), arcname=rel)  # resolve() re-checks every path stays inside the workspace
    return ExportResult(success=True, zip_path=str(zip_path), size=zip_path.stat().st_size)
