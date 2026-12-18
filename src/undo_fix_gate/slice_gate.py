"""AI PR slice budget (700-LOC) and unasked-scope auditor."""

from __future__ import annotations

import fnmatch
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DEFAULT_MAX_LOC = 700

DEFAULT_SENSITIVE_PATTERNS: tuple[str, ...] = (
    "pyproject.toml",
    "package.json",
    "package-lock.json",
    "yarn.lock",
    "Cargo.toml",
    "Cargo.lock",
    ".github/workflows/*",
)


@dataclass(frozen=True, slots=True)
class Finding:
    """Single slice or scope violation finding."""

    rule_id: str
    level: str
    message: str
    path: str
    line: int = 1

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class SliceReport:
    """Result of auditing PR LOC budget and unasked scope."""

    passed: bool
    total_added: int
    total_deleted: int
    total_loc: int
    max_loc: int
    changed_files: tuple[str, ...]
    sensitive_hits: tuple[str, ...]
    out_of_scope_hits: tuple[str, ...]
    findings: tuple[Finding, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "total_added": self.total_added,
            "total_deleted": self.total_deleted,
            "total_loc": self.total_loc,
            "max_loc": self.max_loc,
            "changed_files": list(self.changed_files),
            "sensitive_hits": list(self.sensitive_hits),
            "out_of_scope_hits": list(self.out_of_scope_hits),
            "findings": [f.to_dict() for f in self.findings],
        }


def _matches_any(path: str, patterns: Sequence[str]) -> bool:
    norm = path.replace("\\", "/")
    name = Path(norm).name
    return any(fnmatch.fnmatch(norm, pat) or fnmatch.fnmatch(name, pat) for pat in patterns)


def audit_pr_slice(
    repo_dir: Path | str,
    *,
    base_ref: str = "HEAD",
    max_loc: int = DEFAULT_MAX_LOC,
    allowed_paths: Sequence[str] | None = None,
    sensitive_patterns: Sequence[str] | None = None,
) -> SliceReport:
    """Audit diff LOC budget (`<= max_loc`) and unasked/sensitive file edits."""
    root = Path(repo_dir).resolve()
    git = shutil.which("git") or "/usr/bin/git"
    sens = (
        tuple(sensitive_patterns)
        if sensitive_patterns is not None
        else DEFAULT_SENSITIVE_PATTERNS
    )

    numstat = subprocess.run(
        [git, "-C", str(root), "diff", "--numstat", base_ref],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    total_added = 0
    total_deleted = 0
    changed: list[str] = []

    for raw in numstat.stdout.splitlines():
        parts = raw.split("\t")
        if len(parts) != 3:
            continue
        add_s, del_s, rel = parts
        added = int(add_s) if add_s.isdigit() else 0
        deleted = int(del_s) if del_s.isdigit() else 0
        total_added += added
        total_deleted += deleted
        changed.append(rel)

    status = subprocess.run(
        [git, "-C", str(root), "status", "--porcelain"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    for line in status.stdout.splitlines():
        if line.startswith("?? "):
            rel = line[3:].strip()
            if rel not in changed:
                changed.append(rel)
                p = root / rel
                if p.is_file():
                    total_added += len(p.read_text(encoding="utf-8", errors="replace").splitlines())

    total_loc = total_added + total_deleted
    findings: list[Finding] = []
    sensitive_hits: list[str] = []
    out_of_scope_hits: list[str] = []

    if total_loc > max_loc:
        findings.append(
            Finding(
                rule_id="UFG001",
                level="error",
                message=f"PR slice LOC {total_loc} exceeds max_loc budget of {max_loc}.",
                path=changed[0] if changed else ".",
            )
        )

    for rel in changed:
        in_allowed = allowed_paths is not None and _matches_any(rel, allowed_paths)
        if _matches_any(rel, sens) and not in_allowed:
            sensitive_hits.append(rel)
            findings.append(
                Finding(
                    rule_id="UFG002",
                    level="error",
                    message=f"Unasked modification to sensitive manifest/workflow: {rel}",
                    path=rel,
                )
            )
        if allowed_paths is not None and not in_allowed:
            out_of_scope_hits.append(rel)
            findings.append(
                Finding(
                    rule_id="UFG003",
                    level="error",
                    message=f"Out-of-scope file modified: {rel}",
                    path=rel,
                )
            )

    return SliceReport(
        passed=len(findings) == 0,
        total_added=total_added,
        total_deleted=total_deleted,
        total_loc=total_loc,
        max_loc=max_loc,
        changed_files=tuple(changed),
        sensitive_hits=tuple(sensitive_hits),
        out_of_scope_hits=tuple(out_of_scope_hits),
        findings=tuple(findings),
    )
