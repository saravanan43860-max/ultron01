import json

import pytest
from pydantic import ValidationError

from app.providers.base import inline_refs
from app.schemas.understanding import RequestAnalysis
from tests.helpers import VALID_ANALYSIS


def variant(**over):
    return {**VALID_ANALYSIS, **over}


def task(id_, kind="pdf", deps=()):
    return {"id": id_, "kind": kind, "title": id_, "depends_on": list(deps)}


def test_valid_analysis_and_parameter_coercion():
    a = RequestAnalysis.model_validate(VALID_ANALYSIS)
    assert a.tasks[0].parameters == {"pages": "4"}


def test_multi_task_with_dependency():
    a = RequestAnalysis.model_validate(variant(tasks=[task("t1", "website"), task("t2", "pptx", ["t1"])]))
    assert [t.kind for t in a.tasks] == ["website", "pptx"]


@pytest.mark.parametrize(
    "bad",
    [
        variant(tasks=[task("t1"), task("t1")]),  # duplicate ids
        variant(tasks=[task("t1", deps=["t9"])]),  # unknown dependency
        variant(tasks=[task("t1", deps=["t1"])]),  # self dependency
        variant(tasks=[task("t1", deps=["t2"]), task("t2", deps=["t1"])]),  # dependency cycle
        variant(tasks=[task("t1", deps=["t2"]), task("t2", deps=["t1"])]),  # cycle
        variant(intent="chat"),  # chat with tasks
        variant(tasks=[]),  # create without tasks
        variant(intent="clarify", tasks=[], needs_clarification=True, clarification_question=" "),
        variant(tasks=[{**task("t1"), "kind": "teleport"}]),  # unknown kind
    ],
)
def test_invalid_analyses_rejected(bad):
    with pytest.raises(ValidationError):
        RequestAnalysis.model_validate(bad)


def test_clarification_and_chat_are_valid():
    RequestAnalysis.model_validate(
        {"intent": "clarify", "summary": "s", "needs_clarification": True, "clarification_question": "What kind of shop?"}
    )
    RequestAnalysis.model_validate({"intent": "chat", "summary": "greeting"})


def test_inline_refs_removes_all_refs():
    schema = inline_refs(RequestAnalysis.model_json_schema())
    dumped = json.dumps(schema)
    assert "$ref" not in dumped and "$defs" not in dumped
    assert "website" in dumped  # task kinds survive inlining
