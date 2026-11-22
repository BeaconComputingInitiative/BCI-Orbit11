#!/usr/bin/env python3
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: recorded in components/satellite1-intake/SHA256SUMS
"""Redacted, untrusted APOGEE/PARALLAX review projection from encrypted quarantine.

Produce a handoff IF AND ONLY IF each decrypted record validates against
SATELLITE1's published wire format AND its stored byte digest matches.
No automated defense, training admission, or raw location leaves quarantine.
"""
from __future__ import annotations
import argparse
import hashlib
import hmac
import json
from pathlib import Path
import os
import re
import sys

from orbit11_receiver import IntakeDatabase, parse_batch, ValidationError, INITIATIVE, SEAL

PROJECTION_SCHEMA = "orbit11.satellite1.review.v1"
CLASSIFICATIONS = frozenset({
    "SUSPECTED_ROGUE_CELL", "CELLULAR_ANOMALY", "NO_ANOMALY_OBSERVED", "INSUFFICIENT_EVIDENCE"
})
REASON_CODES = frozenset({
    "LTE_NR_TO_2G_DOWNGRADE", "SIM_HOME_PLMN_DISAGREEMENT", "STATIONARY_SIGNAL_SURGE",
    "NEIGHBOR_VISIBILITY_DROP", "AMBIGUOUS_OR_STALE_CELL_DATA"
})


def _verified_rows(state_dir: Path):
    db = IntakeDatabase(state_dir)
    with db._db() as con:
        rows = con.execute("""SELECT id, record_hash, encrypted_jsonl, batch_digest
                              FROM quarantine_events ORDER BY id""").fetchall()
    for event_id, record_hash, token, batch_digest in rows:
        line = db.cipher.decrypt(token)
        actual = hashlib.sha256(line).hexdigest()
        if not hmac.compare_digest(actual, record_hash):
            raise ValidationError("quarantine record digest mismatch")
        records = parse_batch(line, hashlib.sha256(line).hexdigest())
        if len(records) != 1 or records[0][0] != event_id:
            raise ValidationError("quarantine event identity mismatch")
        if not re.fullmatch(r"[0-9a-f]{64}", batch_digest):
            raise ValidationError("invalid stored batch digest")
        obj = json.loads(line.decode("utf-8"))
        yield obj, record_hash, batch_digest


def _review_item(obj: dict, digest: str, batch_digest: str) -> dict:
    kind = obj["kind"]
    facts = obj.get("facts", {})
    # Never include raw identifiers, tower/cell identity, PLMN, geolocation, SSID, or token.
    # The app's classifications remain *unverified hypotheses*.
    assessment = {"classification": "NOT_ASSESSED", "reason_codes": [], "score": None}
    if kind == "CELL_RISK_ASSESSMENT":
        category = facts.get("classification")
        if category in CLASSIFICATIONS:
            assessment["classification"] = category
        reasons = facts.get("reason_codes")
        if isinstance(reasons, list):
            assessment["reason_codes"] = sorted({x for x in reasons if isinstance(x, str) and x in REASON_CODES})
        score = facts.get("risk_score")
        if isinstance(score, int) and not isinstance(score, bool) and 0 <= score <= 5:
            assessment["score"] = score
    return {
        "initiative": INITIATIVE,
        "developer_seal": SEAL,
        "schema": PROJECTION_SCHEMA,
        "source": "SATELLITE1_ANDROID",
        "source_event_id": obj["event_id"],
        "source_record_sha256": digest,
        "source_batch_sha256": batch_digest,
        "observed_utc_untrusted": obj["timestamp_utc"],
        "source_kind": kind,
        "trust": "QUARANTINED_UNCORROBORATED",
        "apogee": {"observation_type": "mobile-radio-untrusted", "severity": "info"},
        "parallax": {"timeline_utc_untrusted": obj["timestamp_utc"],
                     "assessment": assessment,
                     "correlation_status": "UNVERIFIED"},
        "approved_for_training": False,
        "response_authorized": False,
    }


def projection_bytes(state_dir: Path) -> bytes:
    rows = [_review_item(obj, digest, batch) for obj, digest, batch in _verified_rows(state_dir)]
    rows.sort(key=lambda x: (x["observed_utc_untrusted"], x["source_event_id"]))
    return b"".join((json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8") for x in rows)


def write_preview(state_dir: Path, output: Path) -> tuple[int, str]:
    data = projection_bytes(state_dir)
    if not data:
        raise ValidationError("quarantine empty: nothing to project")
    # Exclusive create prevents overwriting existing, potentially reviewed evidence.
    if output.is_symlink():
        raise ValidationError("symlink destination denied")
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(str(output), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return len(data.splitlines()), hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only SATELLITE1 quarantine review export (redacted)")
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    opts = parser.parse_args()
    count, digest = write_preview(opts.state_dir, opts.output)
    print(f"BEACON COMPUTING INITIATIVE | Developer Seal: {SEAL}")
    print(f"PROJECTION_STATUS: QUARANTINED_UNCORROBORATED")
    print(f"RECORDS: {count}")
    print(f"REVIEW_SHA256: {digest}")
    print("TRAINING: HOLD | CONTAINMENT: HOLD | HOST_IMPORT: NOT_RUN")
    return 0

if __name__ == "__main__":
    sys.exit(main())
