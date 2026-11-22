# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Strict evidence parsing; no implicit trust from labels or producer identity."""
from __future__ import annotations

from datetime import datetime
import hashlib
import hmac
import json
from pathlib import Path
import re
import os
import stat

HEADER = "BEACON COMPUTING INITIATIVE"
SEAL = "CJB-DEV-2026"
EVENT_KINDS = frozenset({"process_suspicious", "file_read", "file_write", "outbound", "usb_mount", "dns_query", "listener", "sensor_gap"})
SHA_RE = re.compile(r"[a-f0-9]{64}\Z")
MAX_BYTES = 2 * 1024 * 1024
MAX_EVENTS = 512

class Hold(ValueError):
    """Evidence gate failure. No action is permitted."""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Hold("duplicate JSON key")
        out[key] = value
    return out


def parse_utc(raw: object) -> datetime:
    if not isinstance(raw, str) or len(raw) > 45:
        raise Hold("missing or malformed UTC timestamp")
    try:
        instant = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise Hold("invalid timestamp") from exc
    if instant.utcoffset() is None or instant.utcoffset().total_seconds() != 0:
        raise Hold("evidence timestamps must be UTC")
    return instant


def validate_event(obj: object) -> dict:
    if not isinstance(obj, dict):
        raise Hold("event must be JSON object")
    if obj.get("kind") not in EVENT_KINDS:
        raise Hold("unknown evidence kind")
    parse_utc(obj.get("ts"))
    for key in ("event_id", "context", "source", "host"):
        val = obj.get(key)
        if not isinstance(val, str) or not val.strip() or len(val) > 150 or any(ord(c) < 32 for c in val):
            raise Hold("invalid evidence identity field: " + key)
    if obj.get("process_key") is not None:
        key = obj["process_key"]
        if not isinstance(key, str) or not key.strip() or len(key) > 150:
            raise Hold("unstable or invalid process_key")
    # Reject unsupported nesting/oversized future fields: the agent needs metadata, not secrets.
    try:
        event_bytes = json.dumps(obj, ensure_ascii=False).encode()
    except (TypeError, ValueError, RecursionError) as exc:
        raise Hold("INVALID_EVENT_STRUCTURE") from exc
    if len(event_bytes) > 8192:
        raise Hold("event exceeds maximum permitted size")
    return obj


def parse_events(raw: bytes) -> list[dict]:
    if not raw or len(raw) > MAX_BYTES or not raw.endswith(b"\n"):
        raise Hold("evidence must be bounded UTF-8 JSONL with final newline")
    lines = raw.splitlines(keepends=True)
    if not 1 <= len(lines) <= MAX_EVENTS:
        raise Hold("event count out of bounds")
    events, ids = [], set()
    for line in lines:
        if not line.endswith(b"\n") or not line.strip():
            raise Hold("invalid event framing")
        try:
            obj = json.loads(line.decode("utf-8"), object_pairs_hook=unique_object)
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
            raise Hold("invalid UTF-8/JSON evidence") from exc
        validate_event(obj)
        if obj["event_id"] in ids:
            raise Hold("duplicate event ID")
        ids.add(obj["event_id"])
        events.append(obj)
    return events


def read_verified(path: Path, expected_sha256: str, maximum: int = MAX_BYTES) -> bytes:
    """Read an integrity-pinned regular file IF AND ONLY IF its bytes match.

    O_NOFOLLOW + fstat on the open descriptor avoid a symlink replacement race.
    The bytes used for parsing are the exact bytes that were digested.
    """
    path = Path(path)
    if not SHA_RE.fullmatch(expected_sha256 or ""):
        raise Hold("EXPECTED_SOURCE_DIGEST_MISSING")
    if not 1 <= maximum <= MAX_BYTES:
        raise Hold("SOURCE_LIMIT_INVALID")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
                raise Hold("EVIDENCE_FILE_INVALID")
            payload = stream.read(maximum + 1)
    except (OSError, ValueError) as exc:
        if isinstance(exc, Hold):
            raise
        raise Hold("EVIDENCE_FILE_UNAVAILABLE") from exc
    if len(payload) > maximum or not hmac.compare_digest(digest(payload), expected_sha256):
        raise Hold("SOURCE_SHA256_MISMATCH")
    return payload
