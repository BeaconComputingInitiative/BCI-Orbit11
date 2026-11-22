# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Bounds, adaptive selection, fail-closed behavior and privacy regressions."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

SRC=Path(__file__).resolve().parents[1]/"src"
sys.path.insert(0,str(SRC))
from bci_orbit11_agent import investigator
from bci_orbit11_agent.planner import next_step, validate_budget, correlation_candidate
from bci_orbit11_agent.schema import Hold
from bci_orbit11_agent.tools import triage, sufficiency, followups


def item(i,kind,host="host-a",source="sensor-a",key=None,offset=0):
    e={"kind":kind,"ts":f"2026-11-22T00:{offset//60:02}:{offset%60:02}+00:00",
       "context":"ctx-private","source":source,"host":host,"event_id":f"case-{i}"}
    if key:e["process_key"]=key
    return e


def correlate_result(*args,**kwargs):
    return {"hypotheses":[{"rule_id":"suspicious-process-outbound",
                            "evidence_ids":["case-1","case-2"],
                            "classification":"corroborated_sequence_for_review"}],
            "automatic_containment_authorized":False}

class InvestigatorTests(unittest.TestCase):
    def setUp(self):
        self.digest="a"*64
        self.events=[item(1,"process_suspicious",source="edr",key="proc-boot-a",offset=1),
                     item(2,"outbound",source="netflow",key="proc-boot-a",offset=12)]

    def test_complete_correlated_review_only(self):
        with mock.patch.object(investigator,"existing_reason",side_effect=correlate_result):
            report=investigator.investigate(self.events,self.digest)
        self.assertEqual(report["status"],"REVIEW_ONLY")
        self.assertEqual(len(report["steps"]),8)
        self.assertEqual(report["assessment"]["assessment"],"CORROBORATED_SEQUENCE_FOR_REVIEW")
        self.assertEqual(report["assessment"]["corroborated_sequences"],1)
        self.assertFalse(report["assessment"]["attack_confirmed"])
        self.assertFalse(report["automatic_containment_authorized"])
        self.assertFalse(report["model_inference_executed"])
        self.assertTrue(all(not a["executes"] for a in report["recommendations"]))
        self.assertNotIn("proc-boot-a",json.dumps(report))
        self.assertNotIn("host-a",json.dumps(report))
        self.assertNotIn("ctx-private",json.dumps(report))

    def test_adaptive_skip_no_pair(self):
        obs=[item(1,"listener"),item(2,"dns_query",source="dns")]
        with mock.patch.object(investigator,"existing_reason",side_effect=AssertionError("must not invoke")):
            report=investigator.investigate(obs,self.digest)
        self.assertEqual(report["status"],"REVIEW_ONLY")
        self.assertEqual(report["assessment"]["assessment"],"INSUFFICIENT_EVIDENCE")
        self.assertEqual(report["steps"][3]["status"],"SKIPPED_NO_PAIR")
        self.assertIn("RETAIN_BASELINE_OBSERVATIONS_FOR_FUTURE_COMPARISON",
                      report["followups"]["priority_review_requests"])

    def test_same_source_never_independently_corrob(self):
        ev=[item(1,"process_suspicious",source="single",key="k"),
            item(2,"outbound",source="single",key="k",offset=10)]
        result={"hypotheses":[],"automatic_containment_authorized":False}
        with mock.patch.object(investigator,"existing_reason",return_value=result):
            report=investigator.investigate(ev,self.digest)
        self.assertEqual(report["assessment"]["assessment"],"INSUFFICIENT_EVIDENCE")
        self.assertEqual(report["assessment"]["corroborated_sequences"],0)

    def test_unavailable_real_corr_produces_sealed_hold(self):
        with mock.patch.object(investigator,"existing_reason",side_effect=Hold("NEURAL_CORRELATION_UNAVAILABLE")):
            report=investigator.investigate(self.events,self.digest)
        self.assertEqual(report["status"],"DEGRADED_HOLD")
        self.assertEqual(report["halt_reason"],"NEURAL_CORRELATION_UNAVAILABLE")
        self.assertEqual(report["halt_stage"],"correlate_sequences")
        self.assertIsNone(report["assessment"])
        self.assertEqual(report["steps"][-1]["status"],"HOLD")
        self.assertFalse(report["automatic_containment_authorized"])

    def test_unexpected_exception_is_redacted(self):
        with mock.patch.object(investigator,"existing_reason",side_effect=RuntimeError("Bearer secret-token private IP")):
            report=investigator.investigate(self.events,self.digest)
        self.assertEqual(report["halt_reason"],"UNEXPECTED_TOOL_EXCEPTION")
        self.assertNotIn("secret-token",json.dumps(report))

    def test_candidate_no_source_does_not_declare_attack(self):
        ev=[item(1,"usb_mount"),item(2,"outbound",source="n",offset=1)]
        with mock.patch.object(investigator,"existing_reason",return_value={"hypotheses":[{
            "rule_id":"usb-network-temporal-cooccurrence","classification":"weak_cooccurrence_only",
            "evidence_ids":["case-1","case-2"]}],"automatic_containment_authorized":False}):
            r=investigator.investigate(ev,self.digest)
        self.assertEqual(r["assessment"]["corroborated_sequences"],0)
        self.assertEqual(r["assessment"]["weak_relationships"],1)
        self.assertIn("CHECK_FILE_TRANSFER_AUDIT_BEFORE_EXFILTRATION_CLAIMS",
                      r["followups"]["priority_review_requests"])

    def test_untrusted_provenance_filtered(self):
        with mock.patch.object(investigator,"existing_reason",return_value={"hypotheses":[],"automatic_containment_authorized":False}):
            r=investigator.investigate(self.events,self.digest,provenance={"auth_token":"leak","source_file_verified":True})
        self.assertNotIn("auth_token",json.dumps(r))
        self.assertTrue(r["source_provenance"]["source_file_verified"])

    def test_insufficient_step_budget(self):
        with mock.patch.object(investigator,"existing_reason",side_effect=correlate_result):
            r=investigator.investigate(self.events,self.digest,max_steps=4)
        self.assertEqual(r["status"],"INCOMPLETE_BUDGET_EXHAUSTED")
        self.assertIsNone(r["assessment"])
        self.assertFalse(r["production_qualified"])

    def test_budget_one_stops_after_inventory(self):
        r=investigator.investigate([item(1,"listener")],self.digest,max_steps=1)
        self.assertEqual(r["status"],"INCOMPLETE_BUDGET_EXHAUSTED")
        self.assertEqual(len(r["steps"]),1)

    def test_time_budget_timeout_is_hold(self):
        with mock.patch.object(investigator.time,"monotonic",side_effect=[0,0,0,120]):
            r=investigator.investigate([item(1,"listener")],self.digest,max_seconds=1.0)
        self.assertEqual(r["status"],"DEGRADED_HOLD")
        self.assertEqual(r["halt_reason"],"TOTAL_TIME_BUDGET_EXHAUSTED")

    def test_invalid_budgets_fail_closed(self):
        for x in (0,9,True,5.5):
            with self.subTest(x=x),self.assertRaises(Hold):
                investigator.investigate([item(1,"listener")],self.digest,max_steps=x)
        for x in (0,-1,True,99,float("nan")):
            with self.subTest(seconds=x),self.assertRaises(Hold):
                investigator.investigate([item(1,"listener")],self.digest,max_seconds=x)

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(Hold):
            investigator.investigate([item(1,"listener"),item(1,"dns_query")],self.digest)

    def test_unknown_process_identity_join_rejected(self):
        events=[item(1,"process_suspicious",source="a",key="k"),item(2,"outbound",source="b",key="j",offset=9)]
        with mock.patch.object(investigator,"existing_reason",side_effect=correlate_result):
            report=investigator.investigate(events,self.digest)
        self.assertEqual(report["status"],"DEGRADED_HOLD")
        self.assertEqual(report["halt_reason"],"CONTRADICTORY_SEQUENCE")

    def test_integrity_journal_chained(self):
        r=investigator.investigate([item(1,"listener")],self.digest)
        prev=self.digest
        for entry in r["steps"]:
            self.assertEqual(entry["previous_journal_sha256"],prev)
            content={k:v for k,v in entry.items() if k not in {"journal_sha256","details"}}
            self.assertEqual(hashlib.sha256(investigator.canonical(content)).hexdigest(),entry["journal_sha256"])
            prev=entry["journal_sha256"]
        self.assertEqual(prev,r["journal_head_sha256"])

    def test_correlation_candidate_is_host_scoped(self):
        e=[item(1,"process_suspicious",host="a"),item(2,"outbound",host="b")]
        self.assertFalse(correlation_candidate(e))

    def test_adaptive_case_priorities(self):
        events=[item(1,"process_suspicious",host="a",key="p"),item(2,"outbound",host="a",source="net",key="p"),
                item(3,"listener",host="b"),item(4,"sensor_gap",host="c")]
        r=triage(events)
        self.assertEqual(r["case_count"],3)
        self.assertEqual(r["reported_cases"][0]["profile"],"PROCESS_OR_FILE_NETWORK_REVIEW")
        self.assertEqual(r["reported_cases"][0]["review_priority"],"elevated")
        self.assertNotIn("host",json.dumps(r))

    def test_no_direct_model_or_network(self):
        r=investigator.investigate([item(1,"listener")],self.digest)
        self.assertFalse(r["neural_training_eligible"])
        self.assertFalse(r["automatic_containment_authorized"])
        self.assertTrue(all(not a["executes"] for a in r["recommendations"]))

if __name__=="__main__":unittest.main()
