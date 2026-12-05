from __future__ import annotations

from typing import Any

from app.tools.base import Tool, UnavailableTool

# (tool name, description, task kinds handled, phase in which the real tool arrives)
_CATALOG: list[tuple[str, str, tuple[str, ...], int | None]] = [
    ("generate_website", "Website generation", ("website",), 4),
    ("generate_code", "Code generation, modification and debugging", ("code_generate", "code_modify", "code_debug"), 4),
    ("generate_pdf", "PDF generation", ("pdf",), 5),
    ("generate_docx", "Word document generation", ("docx",), 5),
    ("generate_xlsx", "Excel spreadsheet generation", ("xlsx",), 6),
    ("generate_pptx", "PowerPoint generation", ("pptx",), 7),
    ("analyze_image", "Image understanding", ("image_analyze",), 8),
    ("generate_image", "Image and logo generation", ("image_generate", "logo"), 8),
    ("edit_image", "Image editing", ("image_edit",), 8),
    ("search_information", "Research and information gathering", ("research",), None),
]


class UnknownToolError(KeyError):
    pass


class ToolRegistry:
    def __init__(self) -> None:
        self._by_name: dict[str, Tool] = {}
        self._by_kind: dict[str, str] = {}

    def register(self, tool: Tool) -> None:
        """Register (or replace) a tool. Later phases replace the unavailable placeholders this way."""
        self._by_name[tool.name] = tool
        for kind in tool.kinds:
            self._by_kind[kind] = tool.name

    def get(self, name: str) -> Tool:
        try:
            return self._by_name[name]
        except KeyError:
            raise UnknownToolError(name) from None

    def for_kind(self, kind: str) -> Tool:
        try:
            return self._by_name[self._by_kind[kind]]
        except KeyError:
            raise UnknownToolError(kind) from None

    def specs(self) -> list[dict[str, Any]]:
        return [t.spec() for t in self._by_name.values()]


def default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    for name, description, kinds, phase in _CATALOG:
        registry.register(UnavailableTool(name, description, kinds, phase))
    return registry
