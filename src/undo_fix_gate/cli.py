"""Command-line interface for undo-fix-gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from undo_fix_gate.sarif import to_sarif
from undo_fix_gate.slice_gate import DEFAULT_MAX_LOC, audit_pr_slice
from undo_fix_gate.witness import verify_undo_fix_witness


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="undo-fix-gate",
        description="Revert-to-HEAD TDD Witness & AI PR Slice Gate.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_wit = sub.add_parser("witness", help="Verify tests fail when fix hunks are reverted to HEAD")
    p_wit.add_argument("--repo", type=Path, default=Path("."))
    p_wit.add_argument("--tests", nargs="+", required=True, help="Test files to run")
    p_wit.add_argument("--revert", nargs="+", required=True, help="Fix files to revert to base")
    p_wit.add_argument("--base", default="HEAD")
    p_wit.add_argument("--timeout", type=int, default=60)
    p_wit.add_argument("--format", choices=["json", "sarif"], default="json")

    p_slc = sub.add_parser("slice", help="Audit 700-LOC slice budget and unasked scope")
    p_slc.add_argument("--repo", type=Path, default=Path("."))
    p_slc.add_argument("--base", default="HEAD")
    p_slc.add_argument("--max-loc", type=int, default=DEFAULT_MAX_LOC)
    p_slc.add_argument("--allow", nargs="*", default=None, help="Allowed glob patterns")
    p_slc.add_argument("--format", choices=["json", "sarif"], default="json")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "witness":
        rep = verify_undo_fix_witness(
            args.repo,
            args.tests,
            args.revert,
            base_ref=args.base,
            timeout=args.timeout,
        )
        payload = to_sarif(witness_report=rep) if args.format == "sarif" else rep.to_dict()
        print(json.dumps(payload, indent=2))
        return 0 if rep.passed else 1

    if args.command == "slice":
        s_rep = audit_pr_slice(
            args.repo,
            base_ref=args.base,
            max_loc=args.max_loc,
            allowed_paths=args.allow,
        )
        payload = to_sarif(slice_report=s_rep) if args.format == "sarif" else s_rep.to_dict()
        print(json.dumps(payload, indent=2))
        return 0 if s_rep.passed else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
