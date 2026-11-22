# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Read-only host-store adapter and 50–200 synthetic endpoint simulation tests."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
from contextlib import closing
import sys
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from bci_orbit11_agent.host import read_host_chain,canonical,GENESIS
from bci_orbit11_agent.schema import Hold,parse_events
from bci_orbit11_agent.investigator import investigate
SPEC=importlib.util.spec_from_file_location("bci_lab_generate",ROOT/"lab"/"generate.py")
generate=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generate)

class HostChainAndLab(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.home=Path(self.tmp.name)
        self.dbpath=self.home/"orbital.sqlite3"
        with closing(sqlite3.connect(self.dbpath)) as db:
            db.execute("CREATE TABLE events(seq INTEGER PRIMARY KEY,ts TEXT,context TEXT,kind TEXT,severity TEXT,data TEXT,prev_hash TEXT,entry_hash TEXT)")

    def append(self,kind,raw_extra=None):
        with closing(sqlite3.connect(self.dbpath)) as db:
            row=db.execute("SELECT seq,entry_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
            previous=row[1] if row else GENESIS
            seq=(row[0]+1) if row else 1
            data=json.dumps(raw_extra or {"ip":"203.0.113.91","path":"/home/private"})
            ts="2026-11-22T00:00:00+00:00"; context="secret-context"
            severity="medium"
            digest=hashlib.sha256(canonical([previous,ts,context,kind,severity,data]).encode()).hexdigest()
            db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?,?)",(seq,ts,context,kind,severity,data,previous,digest))
            db.commit()

    def test_host_verified_without_writing(self):
        self.append("process-anomaly")
        self.append("new-remote-peer")
        before=self.dbpath.read_bytes()
        events,meta=read_host_chain(self.dbpath)
        self.assertEqual(len(events),2)
        self.assertEqual(meta["host_rows_verified"],2)
        self.assertTrue(all("process_key" not in e for e in events))
        self.assertNotIn("203.0.113.91",json.dumps(events))
        self.assertEqual(self.dbpath.read_bytes(),before)
        with mock.patch("bci_orbit11_agent.investigator.existing_reason",return_value={"hypotheses":[],"automatic_containment_authorized":False}):
            report=investigate(events,meta["chain_head_sha256"],source_mode="read_only_host_chain",provenance=meta)
        self.assertEqual(report["status"],"REVIEW_ONLY")
        self.assertEqual(report["assessment"]["corroborated_sequences"],0)
        self.assertNotIn("secret-context",json.dumps(report))

    def test_bad_chain_holds_before_projection(self):
        self.append("process-anomaly")
        with closing(sqlite3.connect(self.dbpath)) as db:db.execute("UPDATE events SET data='{}' WHERE seq=1");db.commit()
        with self.assertRaises(Hold):read_host_chain(self.dbpath)

    def test_host_symlink_holds(self):
        link=self.home/"link.sqlite3"; link.symlink_to(self.dbpath)
        with self.assertRaises(Hold):read_host_chain(link)

    def test_invalid_data_json_holds(self):
        self.append("new-listener", {"x":"v"})
        with closing(sqlite3.connect(self.dbpath)) as db:
            db.execute("UPDATE events SET data=? WHERE seq=1",("not-json",));db.commit()
        with self.assertRaises(Hold):read_host_chain(self.dbpath)

    def test_all_endpoint_sizes_and_provenance(self):
        for n in (50,75,100,125,150,175,200):
            with self.subTest(endpoints=n):
                events,oracle=generate.synthesize(n)
                self.assertEqual(len(events),n+9)
                self.assertEqual(oracle["simulated_endpoint_count"],n)
                self.assertEqual(len({e["host"] for e in events}),n)
                self.assertNotIn("known_cases",json.dumps(events))
                raw=b"".join((json.dumps(e,sort_keys=True,separators=(",", ":"))+"\n").encode() for e in events)
                self.assertEqual(len(parse_events(raw)),n+9)
                self.assertLess(len(raw),2*1024*1024)

    def test_no_live_endpoint_generation(self):
        events,_=generate.synthesize(200)
        self.assertTrue(all(e["host"].startswith("lab-workstation-") for e in events))
        self.assertTrue(all(e["context"]=="lab-net-A" for e in events))

    def test_invalid_endpoint_count(self):
        with self.assertRaises(ValueError):generate.synthesize(225)

if __name__=="__main__":unittest.main()
