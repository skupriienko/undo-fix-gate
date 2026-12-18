"""SARIF v2.1.0 formatter for undo-fix-gate reports."""

from __future__ import annotations

from typing import Any

from undo_fix_gate.slice_gate import SliceReport
from undo_fix_gate.witness import WitnessReport

_SARIF_SCHEMA = (
    "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/"
    "Schemata/sarif-schema-2.1.0.json"
)

_RULES: list[dict[str, Any]] = [
    {
        "id": "UFG001",
        "name": "SliceBudgetExceeded",
        "shortDescription": {"text": "PR diff exceeds maximum LOC slice budget."},
    },
    {
        "id": "UFG002",
        "name": "SensitiveFileModified",
        "shortDescription": {"text": "Unasked modification to sensitive manifest or workflow."},
    },
    {
        "id": "UFG003",
        "name": "OutOfScopeFileModified",
        "shortDescription": {"text": "File modified outside declared allowed scope."},
    },
    {
        "id": "UFG004",
        "name": "UndoFixWitnessFailed",
        "shortDescription": {"text": "Tests did not prove causal dependence on the fix hunk."},
    },
]


def to_sarif(
    *,
    slice_report: SliceReport | None = None,
    witness_report: WitnessReport | None = None,
    tool_name: str = "undo-fix-gate",
    version: str = "1.0.0",
) -> dict[str, Any]:
    """Build a SARIF v2.1.0 document from slice and/or witness reports."""
    results: list[dict[str, Any]] = []

    if slice_report is not None:
        for f in slice_report.findings:
            results.append(
                {
                    "ruleId": f.rule_id,
                    "level": f.level,
                    "message": {"text": f.message},
                    "locations": [
                        {
                            "physicalLocation": {
                                "artifactLocation": {"uri": f.path},
                                "region": {"startLine": f.line},
                            }
                        }
                    ],
                }
            )

    if witness_report is not None and not witness_report.passed:
        target = witness_report.reverted_paths[0] if witness_report.reverted_paths else "."
        results.append(
            {
                "ruleId": "UFG004",
                "level": "error",
                "message": {"text": witness_report.error or "Undo-fix witness failed."},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": target},
                            "region": {"startLine": 1},
                        }
                    }
                ],
            }
        )

    return {
        "$schema": _SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": tool_name,
                        "version": version,
                        "rules": _RULES,
                    }
                },
                "results": results,
            }
        ],
    }
