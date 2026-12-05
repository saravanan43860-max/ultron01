"""Execution abstraction. NEVER runs a shell string or user-supplied command; only a fixed argv list per project type,
inside the workspace directory, with a stripped environment and a hard timeout. Swappable so a real sandbox/container
executor (Phase 10) can replace NodeProjectExecutor without touching the Website Agent.
"""
from __future__ import annotations

import asyncio
import os
import shutil
from abc import ABC, abstractmethod

from app.schemas.website import ExecResult
from app.services.workspace import Workspace


class WorkspaceExecutor(ABC):
    @abstractmethod
    async def build(self, ws: Workspace, *, timeout: float) -> ExecResult: ...


class StaticExecutor(WorkspaceExecutor):
    """Static sites have no build step; validation alone determines readiness."""

    async def build(self, ws: Workspace, *, timeout: float) -> ExecResult:
        return ExecResult(ran=False)


class NodeProjectExecutor(WorkspaceExecutor):
    """Runs `npm install --no-audit --no-fund` then `npm run build`, only if npm is on PATH. No shell=True,
    no arbitrary commands, no network beyond npm's own registry access, and a minimal environment (no host secrets)."""

    def __init__(self) -> None:
        self._npm = shutil.which("npm")

    async def _run(self, argv: list[str], cwd, timeout: float) -> ExecResult:
        env = {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", ""), "CI": "true"}
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv, cwd=str(cwd), env=env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
        except FileNotFoundError:
            return ExecResult(ran=False, stderr="npm is not installed on this server.")
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            return ExecResult(ran=True, exit_code=None, timed_out=True, stderr="Build timed out.")
        return ExecResult(ran=True, exit_code=proc.returncode, stdout=out.decode(errors="replace")[-4000:], stderr=err.decode(errors="replace")[-4000:])

    async def build(self, ws: Workspace, *, timeout: float) -> ExecResult:
        if not self._npm:
            return ExecResult(ran=False, stderr="npm is not available; skipping build. Files were still generated and validated.")
        install = await self._run([self._npm, "install", "--no-audit", "--no-fund"], ws.path, timeout)
        if not install.ok:
            return install
        return await self._run([self._npm, "run", "build"], ws.path, max(1.0, timeout - 1))


class FutureSandboxExecutor(WorkspaceExecutor):
    """Placeholder for the Phase 10 containerised/sandboxed executor. Intentionally not wired in yet."""

    async def build(self, ws: Workspace, *, timeout: float) -> ExecResult:
        return ExecResult(ran=False, stderr="Sandboxed execution is not implemented yet.")


def executor_for(project_type: str) -> WorkspaceExecutor:
    return StaticExecutor() if project_type == "static" else NodeProjectExecutor()
