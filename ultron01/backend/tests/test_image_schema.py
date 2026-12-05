import pytest
from pydantic import ValidationError

from app.schemas.image import ImageSpecification


def spec(**over):
    base = {"prompt": "A futuristic robot logo"}
    base.update(over)
    return base


def test_valid_specification_has_sensible_defaults():
    s = ImageSpecification.model_validate(spec())
    assert s.operation == "generate" and s.width == 1024 and s.height == 1024 and s.number_of_images == 1
    assert s.output_format == "png"


def test_empty_prompt_rejected():
    with pytest.raises(ValidationError):
        ImageSpecification.model_validate(spec(prompt=""))


def test_prompt_over_length_limit_rejected():
    with pytest.raises(ValidationError):
        ImageSpecification.model_validate(spec(prompt="x" * 2001))


@pytest.mark.parametrize("operation", ["generate", "edit", "variation"])
def test_supported_operations(operation):
    assert ImageSpecification.model_validate(spec(operation=operation)).operation == operation


def test_unsupported_operation_rejected():
    with pytest.raises(ValidationError):
        ImageSpecification.model_validate(spec(operation="inpaint"))


@pytest.mark.parametrize("fmt", ["png", "jpeg", "webp"])
def test_supported_output_formats(fmt):
    assert ImageSpecification.model_validate(spec(output_format=fmt)).output_format == fmt


def test_unsupported_output_format_rejected():
    with pytest.raises(ValidationError):
        ImageSpecification.model_validate(spec(output_format="gif"))


def test_width_and_height_bounds():
    # The schema enforces only a loose SANITY ceiling (rejecting negative/zero/absurd values); the deployment's
    # real, much smaller limit (e.g. 1024) is enforced separately by ImageAgent via clamping, not by this schema -
    # see the comment on these fields. A plausible-but-oversized model response like 4096 must stay schema-valid
    # so the agent ever gets a chance to clamp it; only a truly nonsensical value should be rejected here.
    ImageSpecification.model_validate(spec(width=64, height=64))
    ImageSpecification.model_validate(spec(width=9999, height=9999))  # oversized but plausible: accepted, not clamped here
    ImageSpecification.model_validate(spec(width=16384, height=16384))  # the sanity ceiling itself
    with pytest.raises(ValidationError):
        ImageSpecification.model_validate(spec(width=32))
    with pytest.raises(ValidationError):
        ImageSpecification.model_validate(spec(height=16385))


def test_number_of_images_bounds():
    ImageSpecification.model_validate(spec(number_of_images=10))
    ImageSpecification.model_validate(spec(number_of_images=99))  # oversized but plausible: accepted, not clamped here
    with pytest.raises(ValidationError):
        ImageSpecification.model_validate(spec(number_of_images=0))
    with pytest.raises(ValidationError):
        ImageSpecification.model_validate(spec(number_of_images=101))


def test_specification_round_trips_through_json():
    s = ImageSpecification.model_validate(spec(
        negative_prompt="no text", style="cyberpunk", input_image="prior.png", output_filename="robot-logo",
    ))
    assert ImageSpecification.model_validate_json(s.model_dump_json()) == s
