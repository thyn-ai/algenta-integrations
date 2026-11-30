#!/usr/bin/env python3
"""Reject compiled requirements that drop declarations or SHA-256 hashes."""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path

_NAME = r"[A-Za-z0-9][A-Za-z0-9._-]*"
_DECLARATION = re.compile(
    rf"^(?P<name>{_NAME})(?:\[[^\]]+\])?(?=\s*(?:[<>=!~;]|$))"
)
_PIN = re.compile(rf"^(?P<name>{_NAME})(?:\[[^\]]+\])?==(?P<version>[^\s;]+)(?=\s|;|$)")
_SHA256 = re.compile(r"--hash=sha256:[0-9a-f]{64}(?=\s|$)")
_ALLOWED_OPTIONS = (
    "--index-url",
    "--extra-index-url",
    "--find-links",
    "--trusted-host",
    "--no-binary",
    "--only-binary",
)


def _normalise(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _logical_lines(text: str) -> Iterator[str]:
    continuation = ""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = line.split(" #", 1)[0].rstrip()
        if not line:
            continue
        if line.endswith("\\"):
            continuation += line[:-1].rstrip() + " "
            continue
        yield continuation + line
        continuation = ""
    if continuation:
        raise ValueError("unterminated line continuation")


def _declared_packages(source: str) -> set[str]:
    packages = set()
    for line in _logical_lines(source):
        match = _DECLARATION.match(line)
        if not match or line.startswith("-"):
            raise ValueError(f"unsupported direct requirement: {line}")
        packages.add(_normalise(match.group("name")))
    if not packages:
        raise ValueError("no direct requirements declared")
    return packages


def validate_lock(source: str, compiled: str) -> list[str]:
    """Return deterministic validation errors for one source/lock pair."""
    try:
        declared = _declared_packages(source)
        entries = list(_logical_lines(compiled))
    except ValueError as error:
        return [str(error)]

    errors = []
    compiled_packages = set()
    for entry in entries:
        if entry.startswith(_ALLOWED_OPTIONS):
            continue
        declaration = _DECLARATION.match(entry)
        if declaration:
            package = _normalise(declaration.group("name"))
            compiled_packages.add(package)
        else:
            errors.append(f"unsupported compiled requirement: {entry}")
            continue
        if not _PIN.match(entry):
            errors.append(f"{package}: expected an exact == pin")
        if not _SHA256.search(entry):
            errors.append(f"{package}: missing SHA-256 hash")

    missing = sorted(declared - compiled_packages)
    if missing:
        errors.append(f"missing direct requirements: {', '.join(missing)}")
    return errors


def validate_directory(requirements_dir: Path) -> list[str]:
    errors = []
    config_path = requirements_dir / ".pip-tools.toml"
    try:
        config = tomllib.loads(config_path.read_text(encoding="utf-8"))
        tool_options = config["tool"]["pip-tools"]
        dependabot_options = config["pip-tools"]
        for options, section in (
            (tool_options, "tool.pip-tools"),
            (dependabot_options, "pip-tools"),
        ):
            if options.get("allow-unsafe") is not True:
                errors.append(f"{config_path}: {section}.allow-unsafe must be true")
        if tool_options.get("generate-hashes") is not True:
            errors.append(f"{config_path}: tool.pip-tools.generate-hashes must be true")
    except (OSError, KeyError, TypeError, AttributeError, tomllib.TOMLDecodeError) as error:
        errors.append(f"{config_path}: invalid compiler configuration: {error}")

    sources = sorted(requirements_dir.glob("*.in"))
    if not sources:
        errors.append(f"{requirements_dir}: no .in requirement files found")
    for source_path in sources:
        lock_path = source_path.with_suffix(".txt")
        try:
            source = source_path.read_text(encoding="utf-8")
            compiled = lock_path.read_text(encoding="utf-8")
        except OSError as error:
            errors.append(f"{lock_path}: {error}")
            continue
        errors.extend(f"{lock_path}: {error}" for error in validate_lock(source, compiled))
    return errors


def main() -> int:
    default_dir = Path(__file__).resolve().parents[1] / ".github" / "requirements"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requirements-dir", type=Path, default=default_dir)
    args = parser.parse_args()
    errors = validate_directory(args.requirements_dir)
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1
    count = len(list(args.requirements_dir.glob("*.in")))
    print(f"Validated {count} compiled requirement files with direct pins and SHA-256 hashes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
