# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Read-only snapshot of the existing ORBIT11 host Store hash chain.

Only conservative event projections are allowed. A PID alone never becomes
stable process identity. No SQLite connection writes; no host service calls.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import sqlite3
from contextlib import closing
from urllib.parse import quote
from .schema import Hold, parse_utc

MAX_HOST_ROWS = 25000
GENESIS = "0" * 64
PROJECTION = {
    "process-anomaly": ("process_suspicious", "APOGEE-host-process"),
    "new-remote-peer": ("outbound", "APOGEE-host-network"),
    "new-listener": ("listener", "APOGEE-host-network"),
    "high-risk-listener": ("listener", "APOGEE-host-network"),
    "usb-mounted": ("usb_mount", "APOGEE-host-storage"),
    "sensor-visibility": ("sensor_gap", "APOGEE-sensor-health"),
}


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def read_host_chain(db_path: Path, max_events: int = 512):
    path = Path(db_path)
    if path.is_symlink() or not path.is_file() or not 1 <= max_events <= 512:
        raise Hold("invalid read-only host store path or limit")
    uri = "file:" + quote(str(path.resolve()), safe="/") + "?mode=ro"
    try:
        return _read_chain(uri, max_events)
    except (sqlite3.DatabaseError, UnicodeError, OverflowError) as exc:
        raise Hold("HOST_DATABASE_UNAVAILABLE_OR_INVALID") from exc


def _read_chain(uri: str, max_events: int):
    projected = []
    seen = set()
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        count = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        if count > MAX_HOST_ROWS:
            raise Hold("host chain exceeds audited limit; use an authorized offline snapshot")
        previous = GENESIS
        expected_seq = 1
        for seq, ts, context, kind, severity, data, prev_hash, entry_hash in db.execute(
            "SELECT seq,ts,context,kind,severity,data,prev_hash,entry_hash FROM events ORDER BY seq"
        ):
            if seq != expected_seq:
                raise Hold("host sequence gap or invalid event ordering")
            expected_seq += 1
            basis = canonical([previous, ts, context, kind, severity, data])
            calculated = hashlib.sha256(basis.encode()).hexdigest()
            if prev_hash != previous or entry_hash != calculated:
                raise Hold("host event hash chain failed at seq " + str(seq))
            previous = entry_hash
            if kind not in PROJECTION:
                continue
            # Projection deliberately excludes IP, file paths and process command lines.
            if not isinstance(context, str) or not context or len(context) > 150:
                raise Hold("invalid host context")
            parse_utc(ts)
            try:
                obj = json.loads(data)
            except (TypeError, ValueError) as exc:
                raise Hold("malformed host event data") from exc
            if not isinstance(obj, dict):
                raise Hold("malformed host event object")
            label, source = PROJECTION[kind]
            event_id = "host-event-" + str(seq)
            if event_id in seen:
                raise Hold("duplicate host event id")
            seen.add(event_id)
            projected.append({"kind": label, "ts": ts, "context": context,
                              "source": source, "host": "ORBIT11-host-" + context,
                              "event_id": event_id})
        # Entire chain verified before selecting the tail for the bounded investigation.
        return projected[-max_events:], {"host_rows_verified": count,
                                         "chain_head_sha256": previous,
                                         "input_trust": "HOST_CHAIN_VALID_BUT_SENSOR_CLAIMS_UNVERIFIED",
                                         "source": "read_only_sqlite"}
