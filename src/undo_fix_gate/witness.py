"""Revert-to-HEAD TDD witness verifier using an ephemeral git worktree."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class WitnessReport:
    """Result of proving tests pass with the fix and fail when reverted to HEAD."""

    passed: bool
    with_fix_rc: int
    without_fix_rc: int | None
    reverted_paths: tuple[str, ...]
    missing_in_head: tuple[str, ...]
    worktree_used: bool
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize report to a JSON-compatible dictionary."""
        return asdict(self)


def _git_bin() -> str:
    return shutil.which("git") or "/usr/bin/git"


def _copy_overlay_files(src_root: Path, dst_root: Path, rel_paths: Sequence[str]) -> None:
    """Copy modified or untracked files (e.g. new tests) into the ephemeral worktree."""
    for rel in rel_paths:
        src = src_root / rel
        dst = dst_root / rel
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def verify_undo_fix_witness(
    repo_dir: Path | str,
    test_paths: Sequence[str],
    revert_paths: Sequence[str],
    *,
    runner_cmd: Sequence[str] | None = None,
    base_ref: str = "HEAD",
    timeout: int = 60,
) -> WitnessReport:
    """Prove `test_paths` pass with the fix applied and fail when `revert_paths` are at `base_ref`.

    Runs the unfixed check inside an ephemeral `git worktree` so the caller's working
    tree is never mutated.
    """
    root = Path(repo_dir).resolve()
    cmd = list(runner_cmd) if runner_cmd else [sys.executable, "-m", "pytest", "-q", *test_paths]
    git = _git_bin()

    with_fix = subprocess.run(
        cmd,
        cwd=str(root),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if with_fix.returncode != 0:
        return WitnessReport(
            passed=False,
            with_fix_rc=with_fix.returncode,
            without_fix_rc=None,
            reverted_paths=tuple(revert_paths),
            missing_in_head=(),
            worktree_used=False,
            error="Tests did not pass with the fix applied.",
        )

    missing_in_head: list[str] = []
    for rel in revert_paths:
        chk = subprocess.run(
            [git, "-C", str(root), "cat-file", "-e", f"{base_ref}:{rel}"],
            capture_output=True,
            timeout=15,
            check=False,
        )
        if chk.returncode != 0:
            missing_in_head.append(rel)

    if missing_in_head:
        return WitnessReport(
            passed=False,
            with_fix_rc=with_fix.returncode,
            without_fix_rc=None,
            reverted_paths=tuple(revert_paths),
            missing_in_head=tuple(missing_in_head),
            worktree_used=False,
            error=f"Revert target(s) not present in {base_ref}: {', '.join(missing_in_head)}",
        )

    with tempfile.TemporaryDirectory(prefix="undo_fix_wt_") as tmp_dir:
        wt_path = Path(tmp_dir) / "wt"
        add_proc = subprocess.run(
            [git, "-C", str(root), "worktree", "add", "--detach", str(wt_path), base_ref],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if add_proc.returncode != 0:
            return WitnessReport(
                passed=False,
                with_fix_rc=with_fix.returncode,
                without_fix_rc=None,
                reverted_paths=tuple(revert_paths),
                missing_in_head=(),
                worktree_used=False,
                error=f"git worktree add failed: {add_proc.stderr.strip()}",
            )

        try:
            _copy_overlay_files(root, wt_path, test_paths)
            without_fix = subprocess.run(
                cmd,
                cwd=str(wt_path),
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            unfixed_failed = without_fix.returncode != 0
            return WitnessReport(
                passed=unfixed_failed,
                with_fix_rc=with_fix.returncode,
                without_fix_rc=without_fix.returncode,
                reverted_paths=tuple(revert_paths),
                missing_in_head=(),
                worktree_used=True,
                error=""
                if unfixed_failed
                else "Tests still passed after reverting fix hunks (tautological test).",
            )
        finally:
            subprocess.run(
                [git, "-C", str(root), "worktree", "remove", "--force", str(wt_path)],
                capture_output=True,
                timeout=30,
                check=False,
            )
