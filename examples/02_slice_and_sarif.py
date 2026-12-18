"""Example 2: AI PR slice budget & SARIF v2.1.0 output."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

from undo_fix_gate import audit_pr_slice, to_sarif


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
        (repo / "app.py").write_text("x = 1\n")
        (repo / "pyproject.toml").write_text("[project]\nname='demo'\n")
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, timeout=30)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, timeout=30)

        (repo / "pyproject.toml").write_text("[project]\nname='demo'\nversion='1.0.1'\n")
        report = audit_pr_slice(repo, max_loc=700)
        print(json.dumps(to_sarif(slice_report=report), indent=2))


if __name__ == "__main__":
    main()
