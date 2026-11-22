#!/usr/bin/env python3
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Bounded local investigator. Reports are fail-closed and never overwrite evidence."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from .schema import Hold, read_verified, parse_events, digest
from .host import read_host_chain
from .investigator import investigate


def write_sealed_report(output:Path, report:dict) -> str:
    """Create report + manifest only if both names are absent and parent is private."""
    output = Path(output)
    parent = output.parent
    if output.name in {"", ".", ".."} or output.name.endswith(".sha256"):
        raise Hold("INVALID_REPORT_NAME")
    if parent.is_symlink() or not parent.is_dir() or stat.S_IMODE(parent.stat().st_mode) & 0o077:
        raise Hold("REPORT_PARENT_NOT_PRIVATE")
    raw = (json.dumps(report,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode("utf-8")
    if len(raw) > 1024*1024:
        raise Hold("REPORT_TOO_LARGE")
    filehash = hashlib.sha256(raw).hexdigest()
    manifest_name = output.name + ".sha256"
    created = []
    dirflags = os.O_RDONLY | getattr(os,"O_DIRECTORY",0) | getattr(os,"O_NOFOLLOW",0)
    dfd = os.open(parent,dirflags)
    try:
        if stat.S_IMODE(os.fstat(dfd).st_mode) & 0o077:
            raise Hold("REPORT_PARENT_NOT_PRIVATE")
        for name,data in ((output.name,raw),(
            manifest_name,("# BEACON COMPUTING INITIATIVE\n"
                           "# Developer Seal: CJB-DEV-2026\n"
                           f"{filehash}  {output.name}\n").encode("utf-8"))):
            flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os,"O_NOFOLLOW",0)
            fd = os.open(name,flags,0o600,dir_fd=dfd)
            created.append(name)
            with os.fdopen(fd,"wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        os.fsync(dfd)
    except Exception:
        # Delete only exact names this invocation exclusively created.
        for name in reversed(created):
            try: os.unlink(name,dir_fd=dfd)
            except OSError: pass
        raise
    finally:
        os.close(dfd)
    return filehash


def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description="ORBIT11 adaptive investigation (no actuation)")
    select=parser.add_mutually_exclusive_group(required=True)
    select.add_argument("--input",type=Path,help="hash-pinned synthetic evidence JSONL")
    select.add_argument("--host-db",type=Path,help="ORBIT11 read-only event chain")
    parser.add_argument("--input-sha256",help="exact SHA256 required for JSONL")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--max-steps",type=int,default=8)
    parser.add_argument("--max-seconds",type=float,default=10.0)
    args=parser.parse_args(argv)
    try:
        if args.input is not None:
            if not args.input_sha256:
                raise Hold("EXPECTED_SOURCE_DIGEST_MISSING")
            payload=read_verified(args.input,args.input_sha256)
            events=parse_events(payload)
            source_sha=digest(payload)
            mode="verified_jsonl"
            provenance={"source_file_verified":True}
        else:
            events,provenance=read_host_chain(args.host_db)
            if not events: raise Hold("NO_ELIGIBLE_HOST_EVENTS")
            source_sha=provenance["chain_head_sha256"]
            mode="read_only_host_chain"
        report=investigate(events,source_sha,max_steps=args.max_steps,
                           max_seconds=args.max_seconds,source_mode=mode,provenance=provenance)
        report_sha=write_sealed_report(args.output,report)
        print("BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026")
        print("INVESTIGATION:",report["status"])
        print("ASSESSMENT:",(report.get("assessment") or {}).get("assessment","NOT_FINALIZED"))
        print("REPORT_SHA256:",report_sha)
        print("TRAINING: DISABLED | CONTAINMENT: DISABLED | NETWORK: UNUSED")
        return 0 if report["status"]=="REVIEW_ONLY" else 3
    except (Hold, ValueError, OSError, TypeError, KeyError, json.JSONDecodeError) as exc:
        # Do not leak source paths or credentials into terminal logs.
        message=str(exc) if isinstance(exc,Hold) else "VALIDATION_OR_IO_ERROR"
        print("HOLD:",message[:120],file=sys.stderr)
        return 3

if __name__=="__main__":
    raise SystemExit(main())
