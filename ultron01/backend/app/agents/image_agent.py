"""Image Agent: request -> ImageSpecification (LLM, structured) -> real provider call (generate/edit/variation)
-> validate each returned image -> save. Unlike Website/Document/Excel/PowerPoint there is no deterministic local
renderer for pixels; the LLM only ever produces the SPECIFICATION (prompt, size, operation), never image bytes -
actual pixels always come from the configured ImageProvider (Phase 8 spec: "Do not use the LLM as a fake image generator").
"""
from __future__ import annotations

import logging
import re

from app.providers import ChatMessage, LLMProvider
from app.providers.base import ProviderError
from app.schemas.image import GenerationResult, ImageEditPlan, ImageSpecification, ValidationResult
from app.services.image_provider import ImageProvider
from app.services.image_validator import validate_image_bytes, validate_safe_to_decode
from app.services.workspace import Workspace, WorkspaceLimitError, WorkspaceSecurityError

log = logging.getLogger("ultron.image_agent")

_SPEC_SYSTEM = """Turn the user's image request into a structured ImageSpecification by calling submit_image_specification.
Write a clear, visual, descriptive `prompt` suitable for an image-generation model - describe subject, style, composition,
lighting and mood concretely; do not just repeat the user's short request verbatim if it is vague. Set `operation` to
"generate" for a new image, "edit" for a change to an existing image (the caller supplies the input image separately),
or "variation" for "a different version"/"another take" requests. Set `number_of_images` from an explicit count
("4 variations" -> 4), otherwise 1. Pick reasonable square or landscape/portrait dimensions for the request. Use only
what the user actually asked for; do not invent unrelated subject matter."""

_EDIT_SYSTEM = """You are refining an existing image generation/edit request given the CURRENT specification and one new
instruction. Call submit_image_edit with the complete new specification (not a diff): keep fields the instruction
doesn't address, and update prompt/operation/style/count precisely for what was asked."""


class ImageAgentError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "image"


class ImageAgent:
    def __init__(self, llm: LLMProvider, image_provider: ImageProvider, *, max_width: int, max_height: int,
                 max_count: int, max_file_size_mb: float) -> None:
        self.llm = llm
        self.image_provider = image_provider
        self.max_width = max_width
        self.max_height = max_height
        self.max_count = max_count
        self.max_file_size_bytes = int(max_file_size_mb * 1_000_000)

    async def derive_specification(self, *, title: str, requirements: list[str], parameters: dict[str, str],
                                    default_operation: str = "generate") -> ImageSpecification:
        req_text = "; ".join(requirements) or "no specific requirements given"
        params_text = ", ".join(f"{k}={v}" for k, v in parameters.items())
        prompt = (f"Image request: {title}\nRequirements: {req_text}\nParameters: {params_text or 'none'}\n"
                  f"Default operation if the request doesn't say otherwise: {default_operation}")
        spec = await self.llm.structured(
            system=_SPEC_SYSTEM, messages=[ChatMessage("user", prompt)],
            schema=ImageSpecification, name="submit_image_specification",
            description="Submit the structured image specification.",
        )
        spec.width = min(spec.width, self.max_width)
        spec.height = min(spec.height, self.max_height)
        spec.number_of_images = min(spec.number_of_images, self.max_count)
        return spec

    async def edit(self, instruction: str, current_spec: ImageSpecification) -> ImageSpecification:
        prompt = f"Instruction: {instruction}\n\nCurrent specification (JSON):\n{current_spec.model_dump_json()}"
        try:
            plan = await self.llm.structured(
                system=_EDIT_SYSTEM, messages=[ChatMessage("user", prompt)],
                schema=ImageEditPlan, name="submit_image_edit", description="Submit the complete updated specification.",
            )
        except Exception as exc:  # noqa: BLE001 - provider errors are already normalised upstream
            raise ImageAgentError("EDIT_FAILED", "Could not turn the instruction into an image edit.") from exc
        spec = plan.specification
        spec.width = min(spec.width, self.max_width)
        spec.height = min(spec.height, self.max_height)
        spec.number_of_images = min(spec.number_of_images, self.max_count)
        return spec

    async def generate_and_validate(self, spec: ImageSpecification, ws: Workspace, *, input_bytes: bytes | None = None
                                     ) -> tuple[list[str], ValidationResult]:
        """Calls the real provider, validates every returned image, and writes the valid ones. Raises
        ImageAgentError on a hard failure (provider error, unsupported operation, or generation-level failure)."""
        try:
            if spec.operation == "edit":
                if input_bytes is None:
                    raise ImageAgentError("MISSING_INPUT_IMAGE", "Editing an image requires an existing input image.")
                images = await self.image_provider.edit(spec, input_bytes)
            elif spec.operation == "variation":
                if input_bytes is None:
                    raise ImageAgentError("MISSING_INPUT_IMAGE", "Generating a variation requires an existing input image.")
                images = await self.image_provider.variation(spec, input_bytes)
            else:
                images = await self.image_provider.generate(spec)
        except ProviderError as exc:
            raise ImageAgentError(exc.code, exc.message) from exc

        base = _slug(spec.output_filename or spec.prompt[:40])
        filenames: list[str] = []
        all_issues = []
        for i, img in enumerate(images, start=1):
            safety = validate_safe_to_decode(img.data)
            if not safety.valid:
                all_issues.extend(safety.issues)
                continue
            result, sniffed_format, _dims = validate_image_bytes(
                img.data, max_width=self.max_width, max_height=self.max_height, max_file_size_bytes=self.max_file_size_bytes
            )
            if not result.valid:
                all_issues.extend(result.issues)
                continue
            ext = sniffed_format or spec.output_format
            filename = f"{base}-{i}.{ext}" if len(images) > 1 else f"{base}.{ext}"
            try:
                ws.write_bytes(filename, img.data)
            except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
                raise ImageAgentError("WORKSPACE_ERROR", str(exc)) from exc
            filenames.append(filename)

        overall = ValidationResult(valid=bool(filenames) and not all_issues, issues=all_issues)
        return filenames, overall
