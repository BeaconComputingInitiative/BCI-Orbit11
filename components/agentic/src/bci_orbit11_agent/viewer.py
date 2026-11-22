# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Safe local report reader shared by the Qt GUI and unit tests."""
from __future__ import annotations
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
from .schema import Hold, HEADER, SEAL, SHA_RE, unique_object
from .investigator import canonical

MAX_REPORT = 1024*1024
VALID_STATUSES = {"REVIEW_ONLY", "INCOMPLETE_BUDGET_EXHAUSTED", "DEGRADED_HOLD"}


def _regular_bytes(path:Path, max_bytes:int) -> bytes:
    flags=os.O_RDONLY | getattr(os,"O_NOFOLLOW",0) | getattr(os,"O_CLOEXEC",0)
    try:
        fd=os.open(path,flags)
        with os.fdopen(fd,"rb") as stream:
            s=os.fstat(stream.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_size > max_bytes:
                raise Hold("REPORT_FILE_INVALID")
            raw=stream.read(max_bytes+1)
    except OSError as exc:
        raise Hold("REPORT_FILE_UNAVAILABLE") from exc
    if len(raw)>max_bytes:
        raise Hold("REPORT_FILE_TOO_LARGE")
    return raw


def read_report(path:Path) -> dict:
    path=Path(path)
    raw=_regular_bytes(path,MAX_REPORT)
    manifest=_regular_bytes(path.with_name(path.name+".sha256"),1024)
    lines=manifest.decode("ascii",errors="strict").splitlines()
    if len(lines)!=3 or lines[0]!="# BEACON COMPUTING INITIATIVE" or lines[1]!="# Developer Seal: CJB-DEV-2026":
        raise Hold("REPORT_MANIFEST_INVALID")
    expected=re.fullmatch(r"([a-f0-9]{64})  (.+)", lines[2])
    if not expected or expected.group(2)!=path.name:
        raise Hold("REPORT_MANIFEST_INVALID")
    if not hmac.compare_digest(expected.group(1),hashlib.sha256(raw).hexdigest()):
        raise Hold("REPORT_HASH_MISMATCH")
    try:
        report=json.loads(raw.decode("utf-8"),object_pairs_hook=unique_object)
    except (UnicodeDecodeError,ValueError,RecursionError) as exc:
        raise Hold("REPORT_JSON_INVALID") from exc
    if not isinstance(report,dict) or report.get("initiative")!=HEADER or report.get("developer_seal")!=SEAL:
        raise Hold("REPORT_IDENTITY_INVALID")
    if report.get("schema")!="orbit11.investigator.report.v1" or report.get("status") not in VALID_STATUSES:
        raise Hold("REPORT_SCHEMA_INVALID")
    if (report.get("automatic_containment_authorized") is not False
            or report.get("neural_training_eligible") is not False
            or report.get("production_qualified") is not False):
        raise Hold("REPORT_UNSAFE_CAPABILITIES")
    if not isinstance(report.get("input_sha256"),str) or not SHA_RE.fullmatch(report["input_sha256"]):
        raise Hold("REPORT_INPUT_LINK_INVALID")
    journal=report.get("steps")
    if not isinstance(journal,list) or len(journal)>8:
        raise Hold("REPORT_JOURNAL_INVALID")
    prev=report["input_sha256"]
    for n,entry in enumerate(journal,1):
        if not isinstance(entry,dict) or entry.get("step")!=n or entry.get("previous_journal_sha256")!=prev:
            raise Hold("REPORT_JOURNAL_CHAIN_INVALID")
        h=entry.get("journal_sha256")
        if not isinstance(h,str) or not SHA_RE.fullmatch(h):
            raise Hold("REPORT_JOURNAL_CHAIN_INVALID")
        public={k:v for k,v in entry.items() if k not in ("journal_sha256","details")}
        if not hmac.compare_digest(hashlib.sha256(canonical(public)).hexdigest(),h):
            raise Hold("REPORT_JOURNAL_CHAIN_INVALID")
        prev=h
    if report.get("journal_head_sha256")!=prev:
        raise Hold("REPORT_JOURNAL_CHAIN_INVALID")
    if report["status"]=="REVIEW_ONLY" and (not journal or journal[-1]["tool"]!="finalize_report"):
        raise Hold("REPORT_FALSE_COMPLETION")
    return report
