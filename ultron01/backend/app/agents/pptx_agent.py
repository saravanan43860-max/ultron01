"""PowerPoint Agent: request -> PresentationSpecification (LLM, structured) -> render (python-pptx, LLM-free)
-> validate. Same content/render separation as the Website, Document and Excel Agents (Phase 7 spec section on LLM usage).
"""
from __future__ import annotations

import logging

from app.providers import ChatMessage, LLMProvider
from app.schemas.pptx import PptxEditPlan, PresentationSpecification, ValidationResult
from app.services.pptx_generator import generate_pptx
from app.services.pptx_validator import validate
from app.services.workspace import Workspace

log = logging.getLogger("ultron.pptx_agent")

_SPEC_SYSTEM = """Turn the user's presentation request into a structured PresentationSpecification by calling
submit_pptx_specification. Choose a sensible slide count (respect an explicit number if the user gave one) and
organize real content into slides using fitting layouts: "title" for the opener, "title_content" for ordinary
bulleted content, "section" for section dividers, "two_content"/"comparison" when contrasting two things (fill
left_column and right_column), "table" with a `table` field for tabular data, "chart" with a `chart` field for
numeric comparisons, "process"/"timeline"/"diagram" with `diagram_steps` for workflows or sequences, "quote" for a
highlighted quotation, "summary" for a wrap-up, "closing" for a thank-you slide. Pick a `theme` fitting the request
(professional, academic, minimal, modern, corporate, dark). Add brief speaker `notes` where they add real value.
Use only what the user actually asked for as content; do not invent facts, but you are responsible for organizing
real, substantive points per slide, not placeholders."""

_EDIT_SYSTEM = """You are editing an existing generated presentation. You are given its current structured
specification and one instruction. Call submit_pptx_edit with the COMPLETE new specification (not a diff) - keep
every slide the instruction doesn't ask to change, and apply the requested change precisely (add/remove a slide,
change a title, change the theme, add a table/chart/diagram, add notes, etc.)."""


class PptxAgentError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


class PptxAgent:
    def __init__(self, provider: LLMProvider, *, max_slides: int = 100) -> None:
        self.provider = provider
        self.max_slides = max_slides

    async def derive_specification(self, *, title: str, requirements: list[str], parameters: dict[str, str]) -> PresentationSpecification:
        req_text = "; ".join(requirements) or "no specific requirements given"
        params_text = ", ".join(f"{k}={v}" for k, v in parameters.items())
        prompt = f"Presentation request: {title}\nRequirements: {req_text}\nParameters: {params_text or 'none'}"
        return await self.provider.structured(
            system=_SPEC_SYSTEM, messages=[ChatMessage("user", prompt)],
            schema=PresentationSpecification, name="submit_pptx_specification",
            description="Submit the structured presentation specification.",
        )

    def generate_and_validate(self, spec: PresentationSpecification, ws: Workspace) -> tuple[str, ValidationResult]:
        """Render the presentation and validate it. Raises PptxAgentError only on a hard (non-content) failure."""
        result = generate_pptx(spec, ws, max_slides=self.max_slides)
        if not result.success:
            raise PptxAgentError("GENERATION_FAILED", result.message or "PowerPoint generation failed.")
        return result.filename, validate(result.filename, ws, spec)

    async def edit(self, instruction: str, current_spec: PresentationSpecification) -> PresentationSpecification:
        prompt = f"Instruction: {instruction}\n\nCurrent specification (JSON):\n{current_spec.model_dump_json()}"
        try:
            plan = await self.provider.structured(
                system=_EDIT_SYSTEM, messages=[ChatMessage("user", prompt)],
                schema=PptxEditPlan, name="submit_pptx_edit", description="Submit the complete updated specification.",
            )
        except Exception as exc:  # noqa: BLE001 - provider errors are already normalised upstream
            raise PptxAgentError("EDIT_FAILED", "Could not turn the instruction into a presentation edit.") from exc
        return plan.specification
