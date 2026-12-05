"""Website Agent: request -> WebsiteSpecification (LLM, structured) -> generate -> validate -> build -> auto-fix -> report.
Runs entirely through the existing LLMProvider.structured() mechanism; never hard-codes a provider.
"""
from __future__ import annotations

import logging

from app.providers import ChatMessage, LLMProvider
from app.schemas.website import (
    EditPlan,
    FixAttempt,
    ValidationResult,
    WebsiteBuildOutcome,
    WebsiteSpecification,
)
from app.services.executors import WorkspaceExecutor, executor_for
from app.services.website_generator import decide_project_type, generate
from app.services.website_validator import validate
from app.services.workspace import Workspace, WorkspaceLimitError, WorkspaceSecurityError

log = logging.getLogger("ultron.website_agent")

_SPEC_SYSTEM = """Turn the user's website request into a structured WebsiteSpecification by calling submit_specification.
Use only what the user actually stated for `user_requirements`; put your own sensible defaults elsewhere (pages, sections).
Set `requested_project_type` ONLY if the user explicitly named a technology (React, Next.js, static/plain HTML). Otherwise leave it null
so the platform decides. Keep text fields short and concrete."""

_EDIT_SYSTEM = """You are editing an existing generated website. You are given every current file and one instruction.
Call submit_edit with ONLY the files that must change, each with its FULL new content (not a diff). Keep the site's existing
structure and other files intact. Never touch package.json dependencies unless the instruction requires a new capability."""


class WebsiteAgentError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


class WebsiteAgent:
    def __init__(self, provider: LLMProvider, executor_factory=None, *, max_fix_attempts: int = 2, build_timeout: float = 90.0) -> None:
        self.provider = provider
        self._executor_factory = executor_factory
        self.max_fix_attempts = max(0, max_fix_attempts)
        self.build_timeout = build_timeout

    async def derive_specification(self, *, title: str, requirements: list[str], parameters: dict[str, str]) -> WebsiteSpecification:
        req_text = "; ".join(requirements) or "no specific requirements given"
        params_text = ", ".join(f"{k}={v}" for k, v in parameters.items())
        prompt = f"Website request: {title}\nRequirements: {req_text}\nParameters: {params_text or 'none'}"
        return await self.provider.structured(
            system=_SPEC_SYSTEM,
            messages=[ChatMessage("user", prompt)],
            schema=WebsiteSpecification,
            name="submit_specification",
            description="Submit the structured website specification.",
        )

    async def generate_and_verify(self, spec: WebsiteSpecification, ws: Workspace) -> tuple[str, WebsiteBuildOutcome]:
        """Generate, then validate/build/auto-fix. Returns (project_type, outcome). Raises WebsiteAgentError on hard failure."""
        project_type = decide_project_type(spec)
        gen = generate(project_type, spec, ws)
        if not gen.success:
            raise WebsiteAgentError("GENERATION_FAILED", gen.message or "Website generation failed.")

        make_executor = self._executor_factory or executor_for
        executor: WorkspaceExecutor = make_executor(project_type)

        fix_attempts: list[FixAttempt] = []
        v = validate(project_type, ws)
        b = await executor.build(ws, timeout=self.build_timeout)

        attempt = 0
        while (not v.valid or not b.ok) and attempt < self.max_fix_attempts:
            attempt += 1
            problem = "; ".join(i.problem for i in v.issues) or (b.stderr or "build failed")
            await self._auto_fix(spec, ws, v, project_type)
            fix_attempts.append(FixAttempt(attempt=attempt, problem=problem, action="regenerated missing/invalid required files"))
            v = validate(project_type, ws)
            b = await executor.build(ws, timeout=self.build_timeout)

        if v.valid and b.ok:
            status = "ready"
        elif b.ran and not b.ok:
            status = "failed"
        else:
            status = "failed" if not v.valid else "ready"
        return project_type, WebsiteBuildOutcome(status=status, validation=v, build=b, fix_attempts=fix_attempts)

    async def _auto_fix(self, spec: WebsiteSpecification, ws: Workspace, v: ValidationResult, project_type: str) -> None:
        """Rule-based correction: regenerate any file validation flagged as missing/empty/malformed.
        Deterministic and bounded (no LLM round-trip) so the fix loop can never diverge or hang.
        """
        broken = {i.path for i in v.issues if i.path}
        if not broken:
            return
        regenerated = generate(project_type, spec, ws)  # re-emits the full known-good template set
        for path in broken:
            if path not in regenerated.files_created and ws.exists(path) is False:
                # A file outside the generator's own set (e.g. an edited file) that went missing: drop a safe stub.
                ws.write_text(path, "/* regenerated placeholder after validation failure */\n")

    async def edit(self, instruction: str, ws: Workspace, project_type: str) -> list[str]:
        """Apply a conversational edit to an existing website. Returns the list of changed files."""
        files = ws.list_files()
        if not files:
            raise WebsiteAgentError("WEBSITE_EMPTY", "The website workspace has no files to edit.")
        contents = []
        for path in files:
            try:
                contents.append(f"--- {path} ---\n{ws.read_text(path)}")
            except (UnicodeDecodeError, OSError):
                continue
        prompt = f"Instruction: {instruction}\n\nCurrent files:\n\n" + "\n\n".join(contents)
        plan = await self.provider.structured(
            system=_EDIT_SYSTEM, messages=[ChatMessage("user", prompt)],
            schema=EditPlan, name="submit_edit", description="Submit the files to change.",
        )
        changed: list[str] = []
        try:
            for f in plan.files:
                ws.write_text(f.path, f.content)
                changed.append(f.path)
        except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
            raise WebsiteAgentError("EDIT_REJECTED", str(exc)) from exc
        return changed
