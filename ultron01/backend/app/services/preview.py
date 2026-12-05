"""Preview abstraction. Only static sites can be safely previewed today (their files are served as-is, read-only,
through a path-checked route). React/Next.js previews need a real dev-server sandbox, which is Phase 10 work, so
they are honestly reported as unavailable rather than faked.
"""
from __future__ import annotations

from app.schemas.website import PreviewResult, WebsiteStatus


class PreviewService:
    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def preview_for(self, *, project_id: str, website_id: str, project_type: str, status: WebsiteStatus) -> PreviewResult:
        if not self.enabled:
            return PreviewResult(status="unavailable", message="Preview is disabled on this server.")
        if status != "ready":
            return PreviewResult(status="unavailable", message=f"The website is not ready yet (status: {status}).")
        if project_type != "static":
            return PreviewResult(
                status="unavailable",
                message=f"Live preview for {project_type} projects needs a sandboxed dev server, which is not built yet (Phase 10).",
            )
        return PreviewResult(status="ready", preview_url=f"/api/projects/{project_id}/websites/{website_id}/preview/index.html")
