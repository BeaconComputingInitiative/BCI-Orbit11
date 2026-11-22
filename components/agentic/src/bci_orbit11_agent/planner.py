# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Dependency-aware, evidence-adaptive *deterministic* planner.

No generated commands, shell tools, credential access, network access or
model-authored actions. The agent can plan only pure local analysis functions.
"""
from __future__ import annotations
from dataclasses import dataclass
from .schema import Hold

APPROVED_TOOLS = frozenset({
    "inventory_evidence", "sensor_coverage", "triage_cases",
    "correlate_sequences", "assess_sufficiency", "prioritize_followups",
    "draft_remediation", "finalize_report",
})
OBJECTIVES = {
    "inventory_evidence": "Inventory validated evidence without exposing host identities",
    "sensor_coverage": "Detect missing coverage and unverifiable source independence",
    "triage_cases": "Rank investigation cases using observable kinds, not attack probabilities",
    "correlate_sequences": "Apply existing ORBIT11 deterministic chronology/process correlation",
    "assess_sufficiency": "Separate supported sequences, weak coincidence, and unknown intent",
    "prioritize_followups": "Choose the next allowed evidence requests by case and coverage gaps",
    "draft_remediation": "Draft non-executable remediation and verification recommendations",
    "finalize_report": "Seal an audit-ready, review-only report",
}
DEPENDENCIES = {
    "inventory_evidence": set(),
    "sensor_coverage": {"inventory_evidence"},
    "triage_cases": {"sensor_coverage"},
    "correlate_sequences": {"triage_cases"},
    "assess_sufficiency": {"triage_cases", "correlate_sequences"},
    "prioritize_followups": {"assess_sufficiency"},
    "draft_remediation": {"prioritize_followups"},
    "finalize_report": {"draft_remediation"},
}

@dataclass(frozen=True)
class Step:
    ordinal: int
    tool: str
    objective: str
    decision_reason: str


def correlation_candidate(events: list[dict]) -> bool:
    """Use same-host candidate kinds to avoid invoking unnecessary analysis."""
    by_host: dict[tuple[str, str], set[str]] = {}
    for e in events:
        by_host.setdefault((e["context"], e["host"]), set()).add(e["kind"])
    for kinds in by_host.values():
        if "outbound" in kinds and kinds & {
            "process_suspicious", "file_read", "file_write", "usb_mount"
        }:
            return True
    return False


def next_step(completed: set[str], events: list[dict], ordinal: int) -> Step | None:
    """Pick the next stage IF AND ONLY IF every dependency is satisfied.

    Skip neural correlation when no host presents an eligible pair; lack of
    candidate data is explicitly documented by the investigator, not hidden.
    """
    sequence = ["inventory_evidence", "sensor_coverage", "triage_cases",
                "correlate_sequences", "assess_sufficiency", "prioritize_followups",
                "draft_remediation", "finalize_report"]
    for tool in sequence:
        if tool in completed:
            continue
        if not DEPENDENCIES[tool] <= completed:
            raise Hold("planner dependency invariant failed: " + tool)
        if tool == "correlate_sequences":
            reason = "correlate eligible event pairs on the same host and context" if correlation_candidate(events) else "no eligible same-host pair; correlation will be skipped without claiming benignity"
        elif tool == "prioritize_followups":
            reason = "select evidence requests from the observed gaps and case profiles"
        else:
            reason = "verified predecessor stages completed"
        if tool not in APPROVED_TOOLS:
            raise Hold("tool outside immutable allowlist")
        return Step(ordinal, tool, OBJECTIVES[tool], reason)
    return None


def validate_budget(max_steps: int, max_seconds: float) -> None:
    if type(max_steps) is not int or not 1 <= max_steps <= 8:
        raise Hold("step budget must be an integer from 1 to 8")
    if type(max_seconds) not in (float, int) or not 0.1 <= max_seconds <= 60.0:
        raise Hold("time budget must be between 0.1 and 60 seconds")
