#!/usr/bin/env python3
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: recorded in components/satellite1-intake/SHA256SUMS
"""Explicitly approved, idempotent, metadata-only transfer into ORBIT11 host audit chain.

Apply IF AND ONLY IF the operator has reviewed the exact projection digest,
confirmed the approval phrase, and the host chain verifies with dry-run mode.
Never call Engine.scan or any response/training methods from this bridge.
"""
from __future__ import annotations
import argparse
import hashlib
import hmac
import json
from pathlib import Path
import re
import sys

from projection import projection_bytes

HOST_SRC = Path(__file__).resolve().parents[1] / "host" / "src"
if str(HOST_SRC) not in sys.path:
    sys.path.insert(0, str(HOST_SRC))
from bci_orbital.store import Store, canonical, utcnow, GENESIS

CONFIRM_PHRASE = "APPROVE-REDACTED-SATELLITE1-IMPORT"
HOST_CONTEXT = "ctx-satellite1-untrusted"
HOST_KIND = "satellite1-review-metadata"

class Hold(Exception):
    pass


def bridge(state_dir: Path, orbital_home: Path, expected_sha256: str,
           operator_phrase: str, apply: bool = False) -> dict:
    projection = projection_bytes(state_dir)
    digest = hashlib.sha256(projection).hexdigest()
    if not projection:
        raise Hold("no records")
    if not apply:
        return {"status": "DRY_RUN", "records": len(projection.splitlines()), "sha256": digest}
    if not re.fullmatch(r"[a-f0-9]{64}", expected_sha256 or "") or not hmac.compare_digest(digest, expected_sha256):
        raise Hold("review digest not approved or mismatch")
    if operator_phrase != CONFIRM_PHRASE:
        raise Hold("operator approval phrase missing")
    events = [json.loads(l) for l in projection.splitlines()]
    # These are already redacted and authenticated against our encrypted quarantine source.
    store = Store(orbital_home)
    imported = 0
    duplicates = 0
    try:
        verified, _, bad_seq = store.verify_chain()
        if not verified:
            raise Hold(f"host chain failed before import at seq {bad_seq}")
        if store.control("response_mode", "dry-run") != "dry-run":
            raise Hold("host response_mode not dry-run; no import permitted")
        con = store.con
        con.execute("BEGIN IMMEDIATE")
        try:
            con.execute("""CREATE TABLE IF NOT EXISTS satellite1_review_imports(
                        source_event_id TEXT PRIMARY KEY, source_record_hash TEXT NOT NULL,
                        host_event_seq INTEGER NOT NULL, imported_utc TEXT NOT NULL)""")
            prev = con.execute("SELECT entry_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
            previous = prev[0] if prev else GENESIS
            for event in events:
                eid, record_hash = event["source_event_id"], event["source_record_sha256"]
                old = con.execute("SELECT source_record_hash FROM satellite1_review_imports WHERE source_event_id=?",
                                  (eid,)).fetchone()
                if old is not None:
                    if not hmac.compare_digest(old[0], record_hash):
                        raise Hold("host id collision with different record digest")
                    duplicates += 1
                    continue
                event_time = utcnow()
                # Host receives ONLY redacted, untrusted metadata. Never raw phone fields.
                metadata = {"projection": event, "classification_status": "UNVERIFIED",
                            "evidence_origin": "SATELLITE1_ENCRYPTED_QUARANTINE",
                            "response_eligible": False, "training_eligible": False}
                encoded_data = canonical(metadata)
                basis = canonical([previous, event_time, HOST_CONTEXT, HOST_KIND, "info", encoded_data])
                entry_hash = hashlib.sha256(basis.encode()).hexdigest()
                cur = con.execute("""INSERT INTO events(ts,context,kind,severity,data,prev_hash,entry_hash)
                    VALUES(?,?,?,?,?,?,?)""", (event_time, HOST_CONTEXT, HOST_KIND, "info",
                                           encoded_data, previous, entry_hash))
                con.execute("""INSERT INTO satellite1_review_imports
                    (source_event_id,source_record_hash,host_event_seq,imported_utc)
                    VALUES(?,?,?,?)""", (eid, record_hash, cur.lastrowid, event_time))
                previous = entry_hash
                imported += 1
            con.commit()
        except Exception:
            con.rollback()
            raise
        ok, count, bad = store.verify_chain()
        if not ok:
            raise Hold(f"host chain invalid after import: {bad}")
        return {"status": "PASS_REVIEW_ONLY", "imported": imported, "duplicates": duplicates,
                "review_sha256": digest, "host_chain_events": count,
                "response": "DISABLED", "training": "DISABLED"}
    finally:
        store.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Approval-gated ORBIT11 review-metadata importer")
    parser.add_argument("--state-dir", required=True, type=Path)
    parser.add_argument("--orbital-home", required=True, type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--review-sha256", default="")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args()
    try:
        result = bridge(args.state_dir, args.orbital_home, args.review_sha256, args.confirm, args.apply)
        print(f"BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026")
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (Hold, ValueError, OSError) as e:
        print(f"HOLD: {e}", file=sys.stderr)
        return 3

if __name__ == "__main__":
    sys.exit(main())
