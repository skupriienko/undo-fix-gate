"""Example 1: Revert-to-HEAD TDD witness on a temporary git repository."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from undo_fix_gate import verify_undo_fix_witness


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, timeout=30)
        subprocess.run(
            ["git", "-C", str(repo), "config", "user.name", "Demo"], check=True, timeout=30
        )
        subprocess.run(
            ["git", "-C", str(repo), "config", "user.email", "demo@example.invalid"],
            check=True,
            timeout=30,
        )

        (repo / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a - b\n")
        (repo / "test_calc.py").write_text(
            "from calc import add\ndef test_add():\n    assert add(1, 2) == 3\n"
        )
        subprocess.run(["git", "-C", str(repo), "add", "calc.py"], check=True, timeout=30)
        subprocess.run(
            ["git", "-C", str(repo), "commit", "-m", "buggy baseline"], check=True, timeout=30
        )

        (repo / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n")
        report = verify_undo_fix_witness(repo, ["test_calc.py"], ["calc.py"])
        print("Witness passed:", report.passed, "worktree_used:", report.worktree_used)


if __name__ == "__main__":
    main()
