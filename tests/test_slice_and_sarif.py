"""Unit tests for PR slice budget, unasked-scope gate, and SARIF v2.1.0 output."""

from __future__ import annotations

import subprocess
from pathlib import Path

from undo_fix_gate import audit_pr_slice, to_sarif


def _init_repo(repo: Path) -> None:
    subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, timeout=30)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True, timeout=30)
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.email", "test@example.invalid"],
        check=True,
        timeout=30,
    )
    (repo / "src.py").write_text("x = 1\n")
    (repo / "pyproject.toml").write_text("[project]\nname='x'\n")
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, timeout=30)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, timeout=30)


def test_slice_passes_within_budget(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    (tmp_path / "src.py").write_text("x = 2\ny = 3\n")
    rep = audit_pr_slice(tmp_path, max_loc=700, allowed_paths=["src.py"])
    assert rep.passed is True
    assert rep.total_loc == 3
    sarif = to_sarif(slice_report=rep)
    assert sarif["version"] == "2.1.0"
    assert sarif["runs"][0]["results"] == []


def test_slice_flags_budget_sensitive_and_unasked_scope(tmp_path: Path) -> None:
    _init_repo(tmp_path)
    (tmp_path / "src.py").write_text("\n".join(f"v{i} = {i}" for i in range(25)) + "\n")
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\nversion='2.0'\n")
    (tmp_path / "extra.py").write_text("z = 9\n")

    rep = audit_pr_slice(tmp_path, max_loc=10, allowed_paths=["src.py"])
    assert rep.passed is False
    rule_ids = {f.rule_id for f in rep.findings}
    assert {"UFG001", "UFG002", "UFG003"}.issubset(rule_ids)

    sarif = to_sarif(slice_report=rep)
    assert len(sarif["runs"][0]["results"]) >= 3
