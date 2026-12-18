# undo-fix-gate

Revert-to-HEAD TDD Witness & AI PR Slice Gate.

- **Zero mandatory runtime dependencies** (`dependencies = []`, Python 3.11+ stdlib only)
- **Revert-to-HEAD TDD Witness (`verify_undo_fix_witness`)**: runs your tests with the fix applied, then reverts implementation hunks to `HEAD` inside an ephemeral `git worktree` (never mutating your working tree) to prove the new/updated tests **fail** without the fix.
- **700-LOC Slice & Unasked-Scope Gate (`audit_pr_slice`)**: flags oversized AI PRs (`> 700` changed lines by default), out-of-scope file edits, and unasked modifications to sensitive dependency/CI manifests (`pyproject.toml`, `package.json`, `.github/workflows/*`).
- **JSON & SARIF v2.1.0 (`to_sarif`)**: emits GitHub Code Scanning compatible SARIF v2.1.0 reports.
- **CLI & MCP**: `undo-fix-gate` CLI and `undo-fix-gate-mcp` stdio JSON-RPC 2.0 server.

## Quick Start

```bash
pip install -e ".[dev]"
undo-fix-gate witness --repo . --tests tests/test_bugfix.py --revert src/pkg/core.py
undo-fix-gate slice --repo . --base HEAD --max-loc 700 --format sarif
undo-fix-gate-mcp
```

## When NOT to Use

- **Pure documentation/asset PRs with no executable tests:** There is no production fix hunk to revert.
- **Large automated codegen/formatting migrations:** Use dedicated codemod verification rather than a 700-LOC slice budget.
