"""Regression test for a real chat_repo.py bug: MessageRepository.list() is followed later in the same class
body by ConversationRepository... no - by MessageRepository.recent(), whose own return annotation is also
`list[Message]`. Without `from __future__ import annotations` making annotations lazy, evaluating that later
annotation resolves the name `list` against the class namespace, where it has by then been rebound to the
`list` METHOD (an async function object) rather than the builtin type - raising
`TypeError: 'function' object is not subscriptable` at import time. This must never regress.
"""
import importlib
import inspect


def test_chat_repo_module_imports_without_a_typeerror():
    module = importlib.import_module("app.repositories.chat_repo")
    assert hasattr(module, "MessageRepository") and hasattr(module, "ConversationRepository")


def test_message_repository_list_method_exists_and_is_callable():
    from app.repositories.chat_repo import MessageRepository

    assert callable(MessageRepository.list)
    assert inspect.iscoroutinefunction(MessageRepository.list)


def test_message_repository_recent_method_survives_the_list_name_shadowing():
    """recent() is defined AFTER list() in the class body - this is exactly the method whose return
    annotation (`list[Message]`) would fail to evaluate if the fix were ever reverted."""
    from app.repositories.chat_repo import MessageRepository

    assert callable(MessageRepository.recent)
    assert inspect.iscoroutinefunction(MessageRepository.recent)


def test_chat_repo_keeps_deferred_annotations_enabled():
    """The fix itself: `from __future__ import annotations` must be the first real line of the module."""
    import app.repositories.chat_repo as module

    source_lines = [line.strip() for line in inspect.getsource(module).splitlines() if line.strip()]
    assert source_lines[0] == "from __future__ import annotations", (
        "chat_repo.py must keep 'from __future__ import annotations' as its first statement - "
        "removing it can reintroduce a TypeError when the module is imported."
    )
