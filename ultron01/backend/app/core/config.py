from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration comes from environment variables. Secrets never reach the frontend."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    storage_dir: Path = Path("./storage")

    database_url: str = "sqlite+aiosqlite:///./ultron.db"

    llm_provider: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""
    llm_timeout_seconds: float = 60.0
    llm_max_retries: int = 2
    llm_max_tokens: int = 4096
    chat_history_limit: int = 20
    task_max_attempts: int = 2
    task_timeout_seconds: float = 120.0
    task_retry_backoff_seconds: float = 0.5

    website_workspace_root: Path = Path("./storage/projects")
    website_max_files: int = 60
    website_max_file_size: int = 300_000
    website_max_fix_attempts: int = 2
    website_build_timeout: float = 90.0
    website_preview_enabled: bool = True

    # Documents share the website workspace root/manager (same storage/projects/<pid>/ tree, different category
    # subfolder: "documents" vs "websites") rather than introducing a second root setting.
    document_max_file_size: int = 5_000_000
    document_max_sections: int = 50
    document_max_table_rows: int = 50
    document_max_table_cols: int = 12

    excel_max_file_size: int = 5_000_000
    excel_max_sheets: int = 20
    excel_max_rows: int = 5000
    excel_max_columns: int = 50
    excel_max_cells: int = 100_000

    pptx_max_file_size: int = 20_000_000
    pptx_max_slides: int = 100
    pptx_max_images: int = 30
    pptx_max_table_rows: int = 50
    pptx_max_table_columns: int = 12
    image_provider: str = ""
    image_api_key: str = ""
    image_model: str = ""
    image_base_url: str = ""
    image_output_format: str = "png"
    image_timeout_seconds: float = 90.0
    image_max_retries: int = 2
    image_max_width: int = 2048
    image_max_height: int = 2048
    image_max_file_size_mb: float = 10.0
    image_max_count: int = 4
    image_max_prompt_length: int = 2000

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_provider and (self.llm_api_key or self.llm_provider == "ollama"))

    @property
    def image_configured(self) -> bool:
        return bool(self.image_provider and self.image_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
