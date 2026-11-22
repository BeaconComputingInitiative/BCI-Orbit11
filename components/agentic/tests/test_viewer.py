# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from bci_orbit11_agent.investigator import investigate
from bci_orbit11_agent.cli import write_sealed_report
from bci_orbit11_agent.viewer import read_report
from bci_orbit11_agent.schema import Hold

class ViewerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)/"report.json"
        ev=[{"kind":"listener","ts":"2026-11-22T01:00:00+00:00", "event_id":"e1",
             "context":"c","source":"s","host":"h"}]
        self.r=investigate(ev,"f"*64)
        write_sealed_report(self.p,self.r)

    def test_verified(self):
        self.assertEqual(read_report(self.p)["status"],"REVIEW_ONLY")

    def test_modified_body_is_rejected(self):
        self.p.write_text(self.p.read_text()+" ")
        with self.assertRaises(Hold):read_report(self.p)

    def test_modified_chain_is_rejected_even_with_resigned_sidecar(self):
        import hashlib
        obj=json.loads(self.p.read_text())
        obj["steps"][0]["journal_sha256"]="0"*64
        raw=(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()
        self.p.write_bytes(raw)
        sidecar=self.p.with_name(self.p.name+".sha256")
        sidecar.write_text("# BEACON COMPUTING INITIATIVE\n# Developer Seal: CJB-DEV-2026\n"+
                           hashlib.sha256(raw).hexdigest()+"  "+self.p.name+"\n")
        with self.assertRaises(Hold):read_report(self.p)

    def test_manifest_missing(self):
        self.p.with_name(self.p.name+".sha256").unlink()
        with self.assertRaises(Hold):read_report(self.p)

    def test_sidecar_symlink_denied(self):
        sidecar=self.p.with_name(self.p.name+".sha256")
        target=self.p.parent/"copy";target.write_bytes(sidecar.read_bytes());sidecar.unlink();sidecar.symlink_to(target)
        with self.assertRaises(Hold):read_report(self.p)

if __name__=="__main__":unittest.main()
