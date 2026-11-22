# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Exercise the actual existing ORBIT11 correlation policy when available in checkout."""
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from bci_orbit11_agent.investigator import investigate
from bci_orbit11_agent.schema import digest
from bci_orbit11_agent.tools import existing_reason
from bci_orbit11_agent.host import GENESIS

class ExistingPolicyTests(unittest.TestCase):
    @unittest.skipUnless((ROOT.parent/"neural"/"src"/"bci_neural"/"reason.py").is_file(),
                         "existing ORBIT11 neural source not present in isolated local overlay")
    def test_actual_existing_correlation_policy(self):
        from importlib.util import spec_from_file_location,module_from_spec
        spec=spec_from_file_location("labgen",ROOT/"lab"/"generate.py")
        mod=module_from_spec(spec);spec.loader.exec_module(mod)
        for n in (50,75,100,125,150,175,200):
            with self.subTest(endpoints=n):
                events,oracle=mod.synthesize(n)
                direct=existing_reason(events)
                matched=[h for h in direct["hypotheses"] if h["classification"]=="corroborated_sequence_for_review"]
                weak=[h for h in direct["hypotheses"] if h["classification"]=="weak_cooccurrence_only"]
                self.assertEqual(len(matched),2)
                self.assertGreaterEqual(len(weak),1)
                digest_input=digest(json.dumps(events,sort_keys=True).encode())
                report=investigate(events,digest_input)
                self.assertEqual(report["status"],"REVIEW_ONLY")
                self.assertEqual(report["assessment"]["corroborated_sequences"],2)
                self.assertFalse(report["assessment"]["attack_confirmed"])
                self.assertFalse(report["automatic_containment_authorized"])

if __name__=="__main__":unittest.main()
