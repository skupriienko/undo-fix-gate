"""Unit tests for undo-fix-gate CLI and MCP server."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from undo_fix_gate.cli import main as cli_main
from undo_fix_gate.mcp_server import handle_request


def test_cli_and_mcp_slice(tmp_path: Path) -> None:
    subprocess.run(["git", "-C", str(tmp_path), "init", "-b", "main"], check=True, timeout=30)
    subprocess.run(
        ["git", "-C", str(tmp_path), "config", "user.name", "Test"], check=True, timeout=30
    )
    subprocess.run(
        ["git", "-C", str(tmp_path), "config", "user.email", "test@example.invalid"],
        check=True,
        timeout=30,
    )
    (tmp_path / "a.py").write_text("a = 1\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "a.py"], check=True, timeout=30)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-m", "init"], check=True, timeout=30)
    (tmp_path / "a.py").write_text("a = 2\n")

    assert cli_main(["slice", "--repo", str(tmp_path), "--format", "sarif"]) == 0

    resp = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "audit_pr_slice",
                "arguments": {"repo_dir": str(tmp_path), "format": "json"},
            },
        }
    )
    assert resp is not None
    data = json.loads(resp["result"]["content"][0]["text"])
    assert data["passed"] is True
