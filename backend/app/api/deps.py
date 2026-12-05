from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.orchestrator import Orchestrator
from app.core.config import get_settings
from app.core.errors import ProviderFailure
from app.db.session import get_session_factory
from app.providers import LLMProvider, ProviderError, build_provider
from app.services.chat_service import ChatService
from app.services.workspace import WorkspaceManager
from app.tools import ToolRegistry, default_registry
from app.tools.document_tool import DocumentTool
from app.tools.excel_tool import ExcelTool
from app.tools.image_tool import ImageTool
from app.tools.pptx_tool import PptxTool
from app.tools.website_tool import WebsiteTool

_provider: LLMProvider | None = None
_workspaces: WorkspaceManager | None = None


def get_settings_dep():
    """Thin wrapper so routes can Depends() on settings like any other dependency."""
    return get_settings()


def get_workspace_manager() -> WorkspaceManager:
    global _workspaces
    if _workspaces is None:
        settings = get_settings()
        _workspaces = WorkspaceManager(
            settings.website_workspace_root, max_files=settings.website_max_files, max_file_size=settings.website_max_file_size
        )
    return _workspaces


def get_tool_registry(
    workspaces: WorkspaceManager = Depends(get_workspace_manager),
    factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> ToolRegistry:
    """Built fresh per request: cheap (placeholders only), and it must always bind the CURRENT session
    factory/workspace manager rather than whichever was live the first time this was ever called."""
    registry = default_registry()
    registry.register(WebsiteTool(workspaces, factory))
    settings = get_settings()
    registry.register(DocumentTool(
        workspaces, factory, max_file_size=settings.document_max_file_size, max_sections=settings.document_max_sections,
        max_table_rows=settings.document_max_table_rows, max_table_cols=settings.document_max_table_cols,
    ))
    registry.register(ExcelTool(
        workspaces, factory, max_file_size=settings.excel_max_file_size, max_sheets=settings.excel_max_sheets,
        max_rows=settings.excel_max_rows, max_columns=settings.excel_max_columns, max_cells=settings.excel_max_cells,
    ))
    registry.register(PptxTool(
        workspaces, factory, max_file_size=settings.pptx_max_file_size, max_slides=settings.pptx_max_slides,
    ))
    registry.register(ImageTool(
        workspaces, factory, settings, max_file_size=int(settings.image_max_file_size_mb * 1_000_000),
        max_width=settings.image_max_width, max_height=settings.image_max_height, max_count=settings.image_max_count,
        max_file_size_mb=settings.image_max_file_size_mb,
    ))
    return registry


def get_provider() -> LLMProvider:
    """Process-wide provider. Raises a structured 503 if the server isn't configured."""
    global _provider
    if _provider is None:
        try:
            _provider = build_provider(get_settings())
        except ProviderError as exc:
            raise ProviderFailure(exc.code, exc.message, exc.retryable, exc.status_code) from exc
    return _provider


async def close_provider() -> None:
    global _provider
    if _provider is not None:
        await _provider.aclose()
        _provider = None


def get_chat_service(
    provider: LLMProvider = Depends(get_provider),
    registry: ToolRegistry = Depends(get_tool_registry),
    factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> ChatService:
    settings = get_settings()
    orchestrator = Orchestrator(
        registry,
        factory,
        provider=provider,
        max_attempts=settings.task_max_attempts,
        task_timeout=max(settings.task_timeout_seconds, settings.website_build_timeout),
        backoff_base=settings.task_retry_backoff_seconds,
    )
    return ChatService(
        factory,
        provider,
        orchestrator,
        settings.chat_history_limit,
        settings.memory_retrieval_limit,
    )
