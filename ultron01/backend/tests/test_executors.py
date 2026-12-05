import asyncio
import uuid

import pytest

from app.services.executors import NodeProjectExecutor, StaticExecutor, executor_for
from app.services.workspace import WorkspaceManager


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=60, max_file_size=300_000).create(uuid.uuid4())


def test_executor_for_static_is_static_executor():
    assert isinstance(executor_for("static"), StaticExecutor)


def test_executor_for_react_and_nextjs_is_node_executor():
    assert isinstance(executor_for("react"), NodeProjectExecutor)
    assert isinstance(executor_for("nextjs"), NodeProjectExecutor)


async def test_static_executor_never_runs_anything(tmp_path):
    result = await StaticExecutor().build(ws(tmp_path), timeout=1)
    assert result.ran is False and result.ok is True


async def test_node_executor_reports_unavailable_when_npm_missing(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.executors.shutil.which", lambda name: None)
    result = await NodeProjectExecutor().build(ws(tmp_path), timeout=1)
    assert result.ran is False and result.ok is True  # not having npm must not count as a build failure


async def test_node_executor_never_uses_shell_and_reports_success(tmp_path, monkeypatch):
    seen_argvs = []

    class FakeProc:
        returncode = 0

        async def communicate(self):
            return b"built", b""

        def kill(self):
            pass

        async def wait(self):
            pass

    async def fake_exec(*argv, **kwargs):
        seen_argvs.append(argv)
        assert "shell" not in kwargs  # never shell=True anywhere
        return FakeProc()

    monkeypatch.setattr("app.services.executors.shutil.which", lambda name: "/usr/bin/npm")
    monkeypatch.setattr("app.services.executors.asyncio.create_subprocess_exec", fake_exec)
    result = await NodeProjectExecutor().build(ws(tmp_path), timeout=5)
    assert result.ok and result.exit_code == 0
    assert seen_argvs[0][:2] == ("/usr/bin/npm", "install") and seen_argvs[1][:2] == ("/usr/bin/npm", "run")


async def test_node_executor_surfaces_nonzero_exit(tmp_path, monkeypatch):
    class FakeProc:
        returncode = 1

        async def communicate(self):
            return b"", b"Module not found"

        def kill(self):
            pass

        async def wait(self):
            pass

    async def fake_exec(*a, **k):
        return FakeProc()

    monkeypatch.setattr("app.services.executors.shutil.which", lambda name: "/usr/bin/npm")
    monkeypatch.setattr("app.services.executors.asyncio.create_subprocess_exec", fake_exec)
    result = await NodeProjectExecutor().build(ws(tmp_path), timeout=5)
    assert not result.ok and result.exit_code == 1 and "Module not found" in result.stderr


async def test_node_executor_enforces_timeout(tmp_path, monkeypatch):
    class HangingProc:
        returncode = None
        killed = False

        async def communicate(self):
            await asyncio.sleep(5)

        def kill(self):
            self.killed = True

        async def wait(self):
            pass

    proc = HangingProc()

    async def fake_exec(*a, **k):
        return proc

    monkeypatch.setattr("app.services.executors.shutil.which", lambda name: "/usr/bin/npm")
    monkeypatch.setattr("app.services.executors.asyncio.create_subprocess_exec", fake_exec)
    result = await NodeProjectExecutor().build(ws(tmp_path), timeout=0.05)
    assert result.timed_out and not result.ok and proc.killed
