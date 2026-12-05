"""Document Agent: request -> DocumentSpecification (LLM, structured) -> render (PDF/DOCX, LLM-free) -> validate.
Content decisions belong to the LLM; layout/file creation/validation belong to the deterministic renderer (Phase 5 spec section 20).
"""
from __future__ import annotations

import logging

from app.providers import ChatMessage, LLMProvider
from app.schemas.document import DocumentEditPlan, DocumentFormat, DocumentSpecification, ValidationResult
from app.services.document_generator import generate
from app.services.document_validator import validate
from app.services.workspace import Workspace, WorkspaceLimitError, WorkspaceSecurityError

log = logging.getLogger("ultron.document_agent")

_SPEC_SYSTEM = """Turn the user's document request into a structured DocumentSpecification by calling submit_specification.
Organize real, substantive content into sections (headings, paragraphs, bullet/numbered lists, tables, quotes or code as
fitting the request) — you are responsible for the document's structure and content, not just a one-line placeholder.
Infer document_type (notes, report, resume, documentation, article, letter, business) from the request. Use only what the
user actually asked for content-wise; you may add reasonable connecting text, but do not invent facts about the user
(e.g. never fabricate a resume's work history). Set `formats` to whichever of "pdf"/"docx" the user asked for, defaulting
to ["pdf"] if unspecified."""

_EDIT_SYSTEM = """You are editing an existing generated document. You are given its current structured specification and one
instruction. Call submit_edit with the COMPLETE new specification (not a diff) — keep everything the instruction doesn't ask
to change, and apply the requested change precisely (add/remove/modify sections, wording, tables, etc.)."""


class DocumentAgentError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


class DocumentAgent:
    def __init__(self, provider: LLMProvider, *, max_sections: int = 50, max_table_rows: int = 50, max_table_cols: int = 12) -> None:
        self.provider = provider
        self.max_sections = max_sections
        self.max_table_rows = max_table_rows
        self.max_table_cols = max_table_cols

    async def derive_specification(
        self, *, title: str, requirements: list[str], parameters: dict[str, str], requested_format: DocumentFormat
    ) -> DocumentSpecification:
        req_text = "; ".join(requirements) or "no specific requirements given"
        params_text = ", ".join(f"{k}={v}" for k, v in parameters.items())
        prompt = (
            f"Document request: {title}\nRequirements: {req_text}\nParameters: {params_text or 'none'}\n"
            f"Requested format for this task: {requested_format}"
        )
        spec = await self.provider.structured(
            system=_SPEC_SYSTEM, messages=[ChatMessage("user", prompt)],
            schema=DocumentSpecification, name="submit_document_specification",
            description="Submit the structured document specification.",
        )
        if requested_format not in spec.formats:
            spec.formats = [*spec.formats, requested_format]
        return spec

    def generate_and_validate(self, spec: DocumentSpecification, fmt: DocumentFormat, ws: Workspace) -> tuple[str, ValidationResult]:
        """Render one format and validate it. Raises DocumentAgentError only on a hard (non-content) failure."""
        result = generate(fmt, spec, ws)
        if not result.success:
            raise DocumentAgentError("GENERATION_FAILED", result.message or f"{fmt.upper()} generation failed.")
        return result.filename, validate(fmt, result.filename, ws)

    async def edit(self, instruction: str, current_spec: DocumentSpecification) -> DocumentSpecification:
        prompt = f"Instruction: {instruction}\n\nCurrent specification (JSON):\n{current_spec.model_dump_json()}"
        try:
            plan = await self.provider.structured(
                system=_EDIT_SYSTEM, messages=[ChatMessage("user", prompt)],
                schema=DocumentEditPlan, name="submit_document_edit", description="Submit the complete updated specification.",
            )
        except Exception as exc:  # noqa: BLE001 - provider errors are already normalised upstream
            raise DocumentAgentError("EDIT_FAILED", "Could not turn the instruction into a document edit.") from exc
        return plan.specification
