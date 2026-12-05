import re
from pathlib import Path


BACKEND = Path(__file__).resolve().parents[1]


def _lock_pins() -> dict[str, tuple[str, bool]]:
    lines = (BACKEND / "requirements.lock").read_text(encoding="utf-8").splitlines()
    pins: dict[str, tuple[str, bool]] = {}
    for index, line in enumerate(lines):
        match = re.match(r"^([A-Za-z0-9_.-]+)==([^\\\s]+)", line)
        if match:
            name = re.sub(r"[-_.]+", "-", match.group(1)).lower()
            has_hash = "--hash=sha256:" in line
            next_line = index + 1
            while next_line < len(lines) and lines[next_line].startswith((" ", "\t")):
                has_hash = has_hash or "--hash=sha256:" in lines[next_line]
                next_line += 1
            pins[name] = (match.group(2), has_hash)
    return pins


def test_requirements_lock_exists_with_hash_pinned_entries():
    pins = _lock_pins()
    assert pins, "requirements.lock is missing or contains no pinned distributions"
    assert all(has_hash for _, has_hash in pins.values())


def test_every_declared_backend_requirement_is_satisfied_by_lock():
    pins = _lock_pins()
    requirements = (BACKEND / "requirements.txt").read_text(encoding="utf-8").splitlines()
    for line in requirements:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?>=([0-9]+(?:\.[0-9]+)*)", line)
        assert match is not None, f"Unrecognized unlocked requirement syntax: {line}"
        name = re.sub(r"[-_.]+", "-", match.group(1)).lower()
        assert name in pins, f"{name} is absent from requirements.lock"
        locked_version = tuple(int(part) for part in pins[name][0].split("."))
        minimum_version = tuple(int(part) for part in match.group(2).split("."))
        width = max(len(locked_version), len(minimum_version))
        assert locked_version + (0,) * (width - len(locked_version)) >= minimum_version + (
            0,
        ) * (width - len(minimum_version)), f"{name} lock pin violates {line}"
