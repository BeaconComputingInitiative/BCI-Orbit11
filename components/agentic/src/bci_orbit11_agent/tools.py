# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Pure, bounded analysis functions and evidence-driven next-step selection.

Never uses shell/HTTP or alters any host, phone, service, process or firewall.
Evidence provenance is self-declared until independently reviewed.
"""
from __future__ import annotations
from collections import Counter, defaultdict
import importlib
from pathlib import Path
import sys
from .schema import Hold, parse_utc, validate_event


def inventory(events: list[dict]) -> dict:
    if not events:
        raise Hold("no evidence")
    for event in events:
        validate_event(event)
    contexts = {(e["context"], e["host"]) for e in events}
    return {
        "total_events": len(events),
        "kinds": dict(sorted(Counter(e["kind"] for e in events).items())),
        "distinct_host_contexts": len(contexts),
        "first_utc": min(parse_utc(e["ts"]) for e in events).isoformat(),
        "last_utc": max(parse_utc(e["ts"]) for e in events).isoformat(),
        "per_host_event_counts": sorted(Counter((e["context"], e["host"]) for e in events).values(), reverse=True),
        "identifiers_redacted": True,
    }


def coverage(events: list[dict]) -> dict:
    gaps = Counter()
    kinds = {e["kind"] for e in events}
    for e in events:
        if e["kind"] == "sensor_gap":
            gaps["sensor_visibility_issue"] += 1
    if "outbound" in kinds and "dns_query" not in kinds:
        gaps["dns_query_not_available"] += 1
    if "process_suspicious" in kinds and not ("file_read" in kinds or "file_write" in kinds):
        gaps["file_activity_not_observed"] += 1
    if any(e["kind"] in {"process_suspicious", "outbound", "file_read", "file_write"}
           and not e.get("process_key") for e in events):
        gaps["stable_process_identity_missing"] += 1
    return {"gaps": dict(sorted(gaps.items())),
            "claimed_source_count": len({e["source"] for e in events}),
            "source_identity_attested": False,
            "additional_independent_evidence_required_for_attack_attribution": True}


def triage(events: list[dict], limit: int = 12) -> dict:
    """Adaptively rank *review priority* by evidence types, never intent.

    Private host/context labels are never included in output. Within each case,
    the underlying event identity is retained only in memory.
    """
    if not 1 <= limit <= 25:
        raise Hold("invalid case triage limit")
    grouped = defaultdict(list)
    for e in events:
        grouped[(e["context"], e["host"])].append(e)
    entries = []
    for _, rows in grouped.items():
        kinds = {x["kind"] for x in rows}
        candidate = "outbound" in kinds and bool(kinds & {"process_suspicious", "file_read", "file_write"})
        cooccur = "usb_mount" in kinds and "outbound" in kinds
        missing = "sensor_gap" in kinds
        claimed_sources = len({x["source"] for x in rows})
        stable = any(x.get("process_key") for x in rows)
        priority = (3 if candidate else 0) + (1 if cooccur else 0) + (1 if missing else 0) + (1 if stable else 0)
        if candidate:
            profile = "PROCESS_OR_FILE_NETWORK_REVIEW"
        elif cooccur:
            profile = "USB_NETWORK_COINCIDENCE_REVIEW"
        elif missing:
            profile = "SENSOR_COVERAGE_REPAIR"
        else:
            profile = "OBSERVATION_ONLY"
        entries.append({"profile": profile, "review_priority": "elevated" if priority >= 4 else "routine",
                        "basis": sorted(kinds), "claimed_source_count": claimed_sources,
                        "event_count": len(rows), "identity_continuity_claimed": stable,
                        "_priority": priority})
    entries.sort(key=lambda x: (-x["_priority"], -x["event_count"], x["profile"], ",".join(x["basis"])))
    cases = []
    for i,e in enumerate(entries[:limit],1):
        item = {k:v for k,v in e.items() if not k.startswith("_")}
        item["case_number"] = i
        cases.append(item)
    return {"case_count": len(entries), "reported_cases": cases,
            "cases_omitted": max(0,len(entries)-limit),
            "review_priority_is_not_attack_probability": True,
            "group_identifiers_redacted": True}


def existing_reason(events: list[dict]) -> dict:
    """Reuse ORBIT11's shipped deterministic neural.reason policy (not inference)."""
    components = Path(__file__).resolve().parents[3]
    neural_src = components / "neural" / "src"
    if not neural_src.is_dir():
        raise Hold("NEURAL_CORRELATION_UNAVAILABLE")
    if str(neural_src) not in sys.path:
        sys.path.insert(0, str(neural_src))
    try:
        module = importlib.import_module("bci_neural.reason")
        result = module.correlate(events, window_minutes=5)
    except (ImportError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise Hold("NEURAL_CORRELATION_UNAVAILABLE") from exc
    if (not isinstance(result,dict) or not isinstance(result.get("hypotheses"),list)
            or result.get("automatic_containment_authorized") is not False):
        raise Hold("CORRELATION_OUTPUT_INVALID")
    return result


def sufficiency(events: list[dict], correlated: dict, cov: dict) -> dict:
    """Do not promote self-declared different source strings to verified independence."""
    ids = {e["event_id"]:e for e in events}
    supported, weak = [], []
    if not isinstance(correlated.get("hypotheses"),list) or len(correlated["hypotheses"]) > 2000:
        raise Hold("CORRELATION_CANDIDATES_UNBOUNDED")
    approved_rules={"suspicious-process-outbound","file-read-followed-by-outbound",
                    "file-write-followed-by-outbound","usb-network-temporal-cooccurrence"}
    for h in correlated.get("hypotheses",[]):
        if not isinstance(h,dict) or h.get("rule_id") not in approved_rules:
            raise Hold("CORRELATION_RULE_UNRECOGNIZED")
        evidence_ids = h.get("evidence_ids")
        if not isinstance(evidence_ids,list) or len(evidence_ids)<2 or not all(isinstance(eid,str) and eid in ids for eid in evidence_ids):
            raise Hold("UNKNOWN_CORRELATED_EVIDENCE")
        if h.get("classification") == "corroborated_sequence_for_review":
            left,right = (ids[x] for x in evidence_ids[:2])
            if not (left.get("process_key") and left.get("process_key")==right.get("process_key")
                    and left["source"]!=right["source"] and left["host"]==right["host"]
                    and left["context"]==right["context"]):
                raise Hold("CONTRADICTORY_SEQUENCE")
            supported.append(h)
        else:
            weak.append(h)
    needs=["Independent endpoint/network corroboration before threat attribution"]
    if not supported:
        needs.insert(0,"Stable process linkage across independently verifiable sources")
    if cov.get("gaps"):
        needs.append("Repair and document sensor visibility gaps")
    return {"assessment":"CORROBORATED_SEQUENCE_FOR_REVIEW" if supported else "INSUFFICIENT_EVIDENCE",
            "corroborated_sequences":len(supported),"weak_relationships":len(weak),
            "attack_confirmed":False,"data_exfiltration_confirmed":False,
            "source_independence_authenticated":False,
            "recommended_next_evidence":needs,"claims_are_hypotheses":True}


def followups(triage_report:dict, coverage_report:dict, assessment:dict) -> dict:
    """Pick the most relevant human-authorized future evidence requests."""
    codes=[]
    profiles={c["profile"] for c in triage_report["reported_cases"]}
    if "PROCESS_OR_FILE_NETWORK_REVIEW" in profiles:
        codes.extend(["VERIFY_PROCESS_ANCESTRY","VERIFY_SIGNED_BINARY_OR_CHANGE_TICKET",
                      "CORROBORATE_NETFLOW_DNS_AND_PROCESS_START_TIME"])
    if "USB_NETWORK_COINCIDENCE_REVIEW" in profiles:
        codes.append("CHECK_FILE_TRANSFER_AUDIT_BEFORE_EXFILTRATION_CLAIMS")
    if "SENSOR_COVERAGE_REPAIR" in profiles or coverage_report.get("gaps"):
        codes.append("REPAIR_SENSOR_GAPS_AND_REPEAT_CAPTURE")
    if assessment["corroborated_sequences"]:
        codes.append("REVIEW_EVENT_TIMELINE_WITH_INDEPENDENT_SENSOR")
    if not codes:
        codes.append("RETAIN_BASELINE_OBSERVATIONS_FOR_FUTURE_COMPARISON")
    # Codes are *requests*, never executable commands or tool invocations.
    return {"priority_review_requests":list(dict.fromkeys(codes))[:8],
            "all_requests_require_authorized_operator":True,
            "no_automatic_data_collection":True,
            "decision":"EVIDENCE_EXHAUSTED_LOCAL_READ_ONLY_SCOPE"}


def recommendations(assessment:dict, coverage_report:dict, followup_report:dict) -> list[dict]:
    items=[{"action":"Preserve verified source evidence and SHA-256 receipt metadata", "mode":"OPERATOR_REVIEW", "executes":False}]
    for request in followup_report["priority_review_requests"][:8]:
        items.append({"action":request,"mode":"OPERATOR_REVIEW", "executes":False})
    items.append({"action":"Do not quarantine assets or alter firewall rules from this report",
                  "mode":"NO_ACTION_AUTHORIZED","executes":False})
    return items
