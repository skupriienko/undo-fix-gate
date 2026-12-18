"""Revert-to-HEAD TDD Witness & AI PR Slice Gate."""

from __future__ import annotations

from undo_fix_gate.sarif import to_sarif
from undo_fix_gate.slice_gate import DEFAULT_MAX_LOC, Finding, SliceReport, audit_pr_slice
from undo_fix_gate.witness import WitnessReport, verify_undo_fix_witness

__version__ = "1.0.0"

__all__ = [
    "DEFAULT_MAX_LOC",
    "Finding",
    "SliceReport",
    "WitnessReport",
    "__version__",
    "audit_pr_slice",
    "to_sarif",
    "verify_undo_fix_witness",
]
