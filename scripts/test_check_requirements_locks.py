#!/usr/bin/env python3
"""Regression tests for check_requirements_locks.py; stdlib only."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_requirements_locks.py"
SPEC = importlib.util.spec_from_file_location("check_requirements_locks", SCRIPT)
assert SPEC and SPEC.loader
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)

HASH = "--hash=sha256:" + "0" * 64
SOURCE = "pydantic>=2.14.4\npip\nsetuptools>=68.0\nwheel\n"


def pin(name: str, version: str, *, hashed: bool = True) -> str:
    suffix = f" \\\n    {HASH}" if hashed else ""
    return f"{name}=={version}{suffix}"


class RequirementsLockTests(unittest.TestCase):
    def test_sdk_238_missing_bootstrap_packages_is_rejected(self) -> None:
        broken_lock = "\n".join((pin("pydantic", "2.14.4"), pin("wheel", "0.48.0")))
        errors = CHECKER.validate_lock(SOURCE, broken_lock)
        self.assertIn("missing direct requirements: pip, setuptools", errors)

    def test_missing_bootstrap_hash_is_rejected(self) -> None:
        broken_lock = "\n".join(
            (
                pin("pydantic", "2.14.4"),
                pin("pip", "26.3", hashed=False),
                pin("setuptools", "84.2.1"),
                pin("wheel", "0.48.0"),
            )
        )
        self.assertIn("pip: missing SHA-256 hash", CHECKER.validate_lock(SOURCE, broken_lock))

    def test_hash_in_comment_does_not_count(self) -> None:
        broken_lock = f"pip==26.3 # {HASH}"
        self.assertIn("pip: missing SHA-256 hash", CHECKER.validate_lock("pip\n", broken_lock))

    def test_unpinned_compiled_package_is_rejected(self) -> None:
        broken_lock = "\n".join(
            (
                pin("pydantic", "2.14.4"),
                pin("pip", "26.3"),
                pin("setuptools", "84.2.1"),
                pin("wheel", "0.48.0"),
                "annotated-types>=0.8.0",
            )
        )
        self.assertIn(
            "annotated-types: expected an exact == pin",
            CHECKER.validate_lock(SOURCE, broken_lock),
        )

    def test_complete_bootstrap_lock_passes(self) -> None:
        compiled = "\n".join(
            (
                pin("pydantic", "2.14.4"),
                pin("pip", "26.3"),
                pin("setuptools", "84.2.1"),
                pin("wheel", "0.48.0"),
            )
        )
        self.assertEqual(CHECKER.validate_lock(SOURCE, compiled), [])

    def test_repository_locks_and_compiler_config_pass(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT)], check=False, cwd=ROOT, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
