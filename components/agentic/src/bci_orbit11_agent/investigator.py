# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Resilient, evidence-adaptive, bounded ORBIT11 read-only investigation.

Stages execute IF AND ONLY IF their immutable allowlist/dependency gates pass.
Failures become traceable HOLD reports; never authorize collection, training,
containment, external calls, or neural model promotion.
"""
from __future__ import annotations
import hashlib
import json
import time
from .schema import Hold, HEADER, SEAL, SHA_RE, validate_event
from .planner import next_step, validate_budget, correlation_candidate, APPROVED_TOOLS
from .tools import inventory, coverage, triage, existing_reason, sufficiency, followups, recommendations

VERSION = "0.1.0-adaptive-research-candidate"
LIMITATIONS = [
    "Adaptive planning is deterministic, not a trained autonomous model",
    "Source names do not prove independent physical sensors",
    "Sequences or anomaly scores cannot establish compromise or exfiltration",
    "No network probes, shell commands, privileged tools or protective actions executed",
    "Step duration checks are cooperative; each allowlisted tool is bounded, not an arbitrary program",
]


def canonical(obj: object) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def investigate(events: list[dict], input_sha256: str, *, max_steps: int = 8,
                max_seconds: float = 10.0, source_mode: str = "verified_jsonl",
                provenance: dict | None = None) -> dict:
    validate_budget(max_steps, max_seconds)
    if not isinstance(input_sha256,str) or not SHA_RE.fullmatch(input_sha256):
        raise Hold("INPUT_DIGEST_INVALID")
    if type(events) is not list or not 1 <= len(events) <= 512:
        raise Hold("EVENT_COUNT_OUT_OF_POLICY")
    if source_mode not in {"verified_jsonl", "read_only_host_chain"}:
        raise Hold("UNAPPROVED_EVIDENCE_MODE")
    ids = set()
    for event in events:
        validate_event(event)
        if event["event_id"] in ids:
            raise Hold("DUPLICATE_EVIDENCE_ID")
        ids.add(event["event_id"])
    # Never pass unvalidated or identifying arbitrary external provenance to output.
    provenance = provenance if isinstance(provenance,dict) else {}
    allowed_provenance = {}
    if provenance.get("source_file_verified") is True:
        allowed_provenance["source_file_verified"] = True
    if type(provenance.get("host_rows_verified")) is int and 0 <= provenance["host_rows_verified"] <= 25000:
        allowed_provenance["host_rows_verified"] = provenance["host_rows_verified"]
    if isinstance(provenance.get("chain_head_sha256"),str) and SHA_RE.fullmatch(provenance["chain_head_sha256"]):
        allowed_provenance["chain_head_sha256"] = provenance["chain_head_sha256"]
    if provenance.get("input_trust") == "HOST_CHAIN_VALID_BUT_SENSOR_CLAIMS_UNVERIFIED":
        allowed_provenance["input_trust"] = provenance["input_trust"]
    if provenance.get("source") == "read_only_sqlite":
        allowed_provenance["source"] = "read_only_sqlite"
    completed: set[str] = set()
    state: dict = {}
    journal: list[dict] = []
    started = time.monotonic()
    previous = input_sha256
    failure_code = None
    failure_stage = None

    for ordinal in range(1,max_steps+1):
        step = next_step(completed, events, ordinal)
        if step is None:
            break
        result = None
        status = "PASS"
        tool_start = time.monotonic()
        try:
            if step.tool not in APPROVED_TOOLS:
                raise Hold("TOOL_NOT_ALLOWLISTED")
            if tool_start - started >= max_seconds:
                raise Hold("TOTAL_TIME_BUDGET_EXHAUSTED")
            if step.tool == "inventory_evidence":
                result = state["inventory"] = inventory(events)
            elif step.tool == "sensor_coverage":
                result = state["coverage"] = coverage(events)
            elif step.tool == "triage_cases":
                result = state["triage"] = triage(events)
            elif step.tool == "correlate_sequences":
                if not correlation_candidate(events):
                    state["correlation"] = {"hypotheses":[], "automatic_containment_authorized":False}
                    result = {"hypothesis_counts":0,"rule_ids":[],"reason":"NO_ELIGIBLE_SAME_HOST_PAIR"}
                    status = "SKIPPED_NO_PAIR"
                else:
                    state["correlation"] = existing_reason(events)
                    result = {"hypothesis_counts":len(state["correlation"]["hypotheses"]),
                              "rule_ids":sorted({str(h.get("rule_id","unknown"))
                                                 for h in state["correlation"]["hypotheses"]})}
            elif step.tool == "assess_sufficiency":
                if "correlation" not in state or "coverage" not in state:
                    raise Hold("EVIDENCE_GATE_INCOMPLETE")
                result = state["assessment"] = sufficiency(events,state["correlation"],state["coverage"])
            elif step.tool == "prioritize_followups":
                if "assessment" not in state:
                    raise Hold("ASSESSMENT_GATE_INCOMPLETE")
                result = state["followups"] = followups(state["triage"],state["coverage"],state["assessment"])
            elif step.tool == "draft_remediation":
                if "followups" not in state:
                    raise Hold("FOLLOWUP_GATE_INCOMPLETE")
                result = state["remediation"] = recommendations(state["assessment"],state["coverage"],state["followups"])
            elif step.tool == "finalize_report":
                if "remediation" not in state or "assessment" not in state:
                    raise Hold("FINALIZATION_GATES_INCOMPLETE")
                result = {"ready":True,"decision":"REVIEW_ONLY_NO_ACTUATION"}
            else:
                raise Hold("UNEXPECTED_TOOL")
            if time.monotonic()-tool_start >= min(5.0,max_seconds):
                raise Hold("TOOL_TIME_BUDGET_EXHAUSTED")
            if time.monotonic()-started >= max_seconds:
                raise Hold("TOTAL_TIME_BUDGET_EXHAUSTED")
            if len(canonical(result)) > 256 * 1024:
                raise Hold("TOOL_OUTPUT_TOO_LARGE")
        except Hold as exc:
            failure_code = str(exc)[:80] or "EVIDENCE_GATE_HOLD"
            failure_stage = step.tool
        except (ValueError, KeyError, TypeError, IndexError, ImportError, OSError) as exc:
            # No environment detail or raw paths in a potentially shared report.
            failure_code = "TOOL_CONTRACT_OR_SOURCE_ERROR"
            failure_stage = step.tool
        except Exception:
            failure_code = "UNEXPECTED_TOOL_EXCEPTION"
            failure_stage = step.tool
        if failure_code:
            status = "HOLD"
            result = {"reason_code":failure_code, "no_fallback_to_unverified_claims":True}
        digest = hashlib.sha256(canonical(result)).hexdigest()
        journal_entry = {"step":ordinal,"tool":step.tool,"objective":step.objective,
                         "selection_reason":step.decision_reason,"status":status,
                         "result_sha256":digest, "previous_journal_sha256":previous}
        journal_entry["journal_sha256"] = hashlib.sha256(canonical(journal_entry)).hexdigest()
        previous = journal_entry["journal_sha256"]
        if step.tool in {"inventory_evidence","sensor_coverage","triage_cases",
                         "assess_sufficiency","prioritize_followups","draft_remediation"} and not failure_code:
            journal_entry["details"] = result
        journal.append(journal_entry)
        if failure_code:
            break
        completed.add(step.tool)
    full = "finalize_report" in completed and failure_code is None
    if full:
        status = "REVIEW_ONLY"
    elif failure_code:
        status = "DEGRADED_HOLD"
    else:
        status = "INCOMPLETE_BUDGET_EXHAUSTED"
    return {
        "initiative":HEADER,"developer_seal":SEAL,"schema":"orbit11.investigator.report.v1",
        "version":VERSION,"status":status,"source_mode":source_mode,
        "source_provenance":allowed_provenance,"input_sha256":input_sha256,
        "max_steps":max_steps,"max_seconds":max_seconds,
        "steps":journal,"journal_head_sha256":previous,
        "inventory":state.get("inventory"),"coverage":state.get("coverage"),
        "triage":state.get("triage"),"assessment":state.get("assessment"),
        "followups":state.get("followups"),"recommendations":state.get("remediation",[]),
        "hypothesis_rule_ids":sorted({str(h.get("rule_id","unknown"))
                                      for h in state.get("correlation",{}).get("hypotheses",[])}),
        "halt_reason":failure_code or (None if full else "STEP_BUDGET_EXHAUSTED"),
        "halt_stage":failure_stage,
        "model_inference_executed":False,"neural_training_eligible":False,
        "automatic_containment_authorized":False,"production_qualified":False,
        "limitations":LIMITATIONS,
    }
