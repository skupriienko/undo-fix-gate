"""Unit tests for ephemeral worktree Revert-to-HEAD TDD witness."""

from __future__ import annotations

import subprocess
from pathlib import Path

from undo_fix_gate import verify_undo_fix_witness


def _init_repo(repo: Path) -> None:
    subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, timeout=30)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True, timeout=30)
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.email", "test@example.invalid"],
        check=True,
        timeout=30,
    )


def test_witness_proves_fix_dependence_without_mutating_tree(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    (tmp_path / "math_mod.py").write_text("def mul(a: int, b: int) -> int:\n    return a + b\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "math_mod.py"], check=True, timeout=30)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-m", "buggy"], check=True, timeout=30)

    fixed_code = "def mul(a: int, b: int) -> int:\n    return a * b\n"
    (tmp_path / "math_mod.py").write_text(fixed_code)
    (tmp_path / "test_math.py").write_text(
        "from math_mod import mul\ndef test_mul() -> None:\n    assert mul(3, 4) == 12\n"
    )

    rep = verify_undo_fix_witness(tmp_path, ["test_math.py"], ["math_mod.py"])
    assert rep.passed is True
    assert rep.with_fix_rc == 0
    assert rep.without_fix_rc != 0
    assert rep.worktree_used is True
    assert (tmp_path / "math_mod.py").read_text() == fixed_code


def test_witness_fails_on_tautological_test(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    (tmp_path / "mod.py").write_text("VAL = 1\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "mod.py"], check=True, timeout=30)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-m", "base"], check=True, timeout=30)

    (tmp_path / "mod.py").write_text("VAL = 2\n")
    (tmp_path / "test_taut.py").write_text("def test_always() -> None:\n    assert 1 == 1\n")

    rep = verify_undo_fix_witness(tmp_path, ["test_taut.py"], ["mod.py"])
    assert rep.passed is False
    assert "tautological" in rep.error.lower()
