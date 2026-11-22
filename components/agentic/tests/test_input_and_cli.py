# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from bci_orbit11_agent.schema import Hold,read_verified,parse_events,digest
from bci_orbit11_agent.cli import write_sealed_report,main


def one():
    return {"kind":"listener","ts":"2026-11-22T01:02:03+00:00","context":"lab", "source":"sensor",
            "host":"workstation", "event_id":"test-1"}

class SchemaAndCliTests(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root=Path(self.dir.name)
        self.private=self.root/"private"
        self.private.mkdir(mode=0o700)

    def test_good_input(self):
        raw=(json.dumps(one())+"\n").encode()
        self.assertEqual(len(parse_events(raw)),1)
        source=self.root/"evidence.jsonl";source.write_bytes(raw)
        self.assertEqual(read_verified(source,digest(raw)),raw)

    def test_tamper_rejected(self):
        path=self.root/"evidence.jsonl";path.write_text(json.dumps(one())+"\n")
        with self.assertRaises(Hold):read_verified(path,"f"*64)

    def test_symlink_rejected(self):
        path=self.root/"evidence.jsonl";path.write_text(json.dumps(one())+"\n")
        link=self.root/"other.jsonl";link.symlink_to(path)
        with self.assertRaises(Hold):read_verified(link,digest(path.read_bytes()))

    def test_invalid_json_duplicate_keys_rejected(self):
        sample=json.dumps(one())
        sample=sample.replace('"kind": "listener"','"kind": "listener", "kind": "outbound"')
        with self.assertRaises(Hold):parse_events((sample+"\n").encode())

    def test_nonutc_time_rejected(self):
        data=one();data["ts"]="2026-11-22T01:02:03-08:00"
        with self.assertRaises(Hold):parse_events((json.dumps(data)+"\n").encode())

    def test_missing_final_newline(self):
        with self.assertRaises(Hold):parse_events(json.dumps(one()).encode())

    def test_duplicate_event_ids(self):
        data=json.dumps(one())+"\n"
        with self.assertRaises(Hold):parse_events((data+data).encode())

    def test_secret_data_not_reported(self):
        event=one();event["secret_token"]="very-private-password"
        raw=(json.dumps(event)+"\n").encode();path=self.root/"source.jsonl";path.write_bytes(raw)
        dest=self.private/"report.json"
        with contextlib.redirect_stdout(io.StringIO()):
            exitcode=main(["--input",str(path),"--input-sha256",digest(raw),"--output",str(dest)])
        self.assertEqual(exitcode,0)
        self.assertNotIn("very-private-password",dest.read_text())
        self.assertIn("CJB-DEV-2026",dest.read_text())
        self.assertIn(hashlib.sha256(dest.read_bytes()).hexdigest(),(self.private/"report.json.sha256").read_text())

    def test_output_no_clobber(self):
        dest=self.private/"report.json"
        write_sealed_report(dest,{"initiative":"BEACON COMPUTING INITIATIVE"})
        before=dest.read_bytes()
        with self.assertRaises(FileExistsError):write_sealed_report(dest,{"secret":"not allowed"})
        self.assertEqual(dest.read_bytes(),before)

    def test_existing_manifest_not_removed_on_collision(self):
        dest=self.private/"report.json";manifest=self.private/"report.json.sha256"
        manifest.write_text("marker")
        with self.assertRaises(FileExistsError):write_sealed_report(dest,{"x":"y"})
        self.assertFalse(dest.exists())
        self.assertEqual(manifest.read_text(),"marker")

    def test_parent_mode_rejects(self):
        d=self.root/"wide";d.mkdir(mode=0o777);d.chmod(0o755)
        with self.assertRaises(Hold):write_sealed_report(d/"report.json",{})

    def test_cli_degraded_report_is_persisted(self):
        item={"kind":"outbound","ts":"2026-11-22T01:02:03+00:00","context":"lab", "source":"network",
              "host":"workstation", "event_id":"test-2"}
        raw="".join(json.dumps(x)+"\n" for x in (one()|{"kind":"process_suspicious"},item)).encode()
        src=self.root/"events.jsonl";src.write_bytes(raw)
        dest=self.private/"report.json"
        with patch("bci_orbit11_agent.investigator.existing_reason",side_effect=Hold("CORRELATION_UNAVAILABLE")):
            with contextlib.redirect_stdout(io.StringIO()):
                rc=main(["--input",str(src),"--input-sha256",digest(raw),"--output",str(dest)])
        self.assertEqual(rc,3)
        self.assertEqual(json.loads(dest.read_text())["status"],"DEGRADED_HOLD")

    def test_invalid_expected_digest_does_not_create_report(self):
        raw=(json.dumps(one())+"\n").encode()
        src=self.root/"e.jsonl";src.write_bytes(raw)
        dest=self.private/"r.json"
        with contextlib.redirect_stderr(io.StringIO()):
            rc=main(["--input",str(src),"--input-sha256","0"*64,"--output",str(dest)])
        self.assertEqual(rc,3);self.assertFalse(dest.exists())

if __name__=="__main__":unittest.main()
