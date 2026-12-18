"""Stdio JSON-RPC 2.0 MCP server for undo-fix-gate."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from undo_fix_gate.sarif import to_sarif
from undo_fix_gate.slice_gate import DEFAULT_MAX_LOC, audit_pr_slice
from undo_fix_gate.witness import verify_undo_fix_witness

_TOOLS: list[dict[str, Any]] = [
    {
        "name": "verify_undo_fix_witness",
        "description": (
            "Prove new tests pass with fix and fail when reverted to HEAD in a worktree."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_dir": {"type": "string"},
                "test_paths": {"type": "array", "items": {"type": "string"}},
                "revert_paths": {"type": "array", "items": {"type": "string"}},
                "base_ref": {"type": "string"},
            },
            "required": ["repo_dir", "test_paths", "revert_paths"],
        },
    },
    {
        "name": "audit_pr_slice",
        "description": "Check 700-LOC slice budget and unasked/sensitive file edits.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_dir": {"type": "string"},
                "base_ref": {"type": "string"},
                "max_loc": {"type": "integer"},
                "allowed_paths": {"type": "array", "items": {"type": "string"}},
                "format": {"type": "string", "enum": ["json", "sarif"]},
            },
            "required": ["repo_dir"],
        },
    },
]


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP request."""
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "undo-fix-gate-mcp", "version": "1.0.0"},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": _TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "verify_undo_fix_witness":
                w_rep = verify_undo_fix_witness(
                    Path(args["repo_dir"]),
                    args["test_paths"],
                    args["revert_paths"],
                    base_ref=args.get("base_ref", "HEAD"),
                )
                result_obj: Any = w_rep.to_dict()
            elif name == "audit_pr_slice":
                s_rep = audit_pr_slice(
                    Path(args["repo_dir"]),
                    base_ref=args.get("base_ref", "HEAD"),
                    max_loc=int(args.get("max_loc", DEFAULT_MAX_LOC)),
                    allowed_paths=args.get("allowed_paths"),
                )
                fmt = args.get("format")
                result_obj = to_sarif(slice_report=s_rep) if fmt == "sarif" else s_rep.to_dict()
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {name}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(result_obj)}]},
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(exc)},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Unknown method: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        req = json.loads(raw)
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
