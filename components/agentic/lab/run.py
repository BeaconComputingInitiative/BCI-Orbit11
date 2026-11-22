#!/usr/bin/env python3
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Network-isolated synthetic 50–200 endpoint agent challenge runner."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from generate import synthesize, SIZES, HEADER, SEAL
from bci_orbit11_agent.investigator import investigate
from bci_orbit11_agent.cli import write_sealed_report


def main(argv=None)->int:
    p=argparse.ArgumentParser(description="BCI ORBIT11 offline adaptive lab")
    p.add_argument("--endpoints",type=int,choices=SIZES,default=50)
    p.add_argument("--output-dir",type=Path,required=True)
    args=p.parse_args(argv)
    out=args.output_dir
    if out.is_symlink() or not out.is_dir() or os.stat(out).st_mode & 0o077:
        p.error("output directory must already exist with private 0700 permissions")
    events,oracle=synthesize(args.endpoints)
    name=f"lab-{args.endpoints}"
    data=b"".join((json.dumps(e,sort_keys=True,separators=(",", ":"))+"\n").encode() for e in events)
    truth=(json.dumps(oracle,sort_keys=True,indent=2)+"\n").encode()
    input_digest=hashlib.sha256(data).hexdigest()
    report=investigate(events,input_digest,max_steps=8,max_seconds=30)
    paths={"events":out/(name+"-events.jsonl"),
           "oracle":out/(name+"-oracle.json"),
           "report":out/(name+"-investigation.json"),
           "manifest":out/(name+"-SHA256SUMS")}
    if any(p.exists() or p.is_symlink() for p in (*paths.values(),paths["report"].with_name(paths["report"].name+".sha256"))):
        p.error("a lab artifact already exists; preserve prior results and choose a new directory")
    os.umask(0o077)
    created=[]
    try:
        for key,payload in (("events",data),("oracle",truth)):
            path=paths[key]
            fd=os.open(str(path),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            created.append(path)
            with os.fdopen(fd,"wb") as f:
                f.write(payload);f.flush();os.fsync(f.fileno())
        report_digest=write_sealed_report(paths["report"],report)
        created.extend([paths["report"], paths["report"].with_name(paths["report"].name+".sha256")])
        manifest=("# BEACON COMPUTING INITIATIVE\n# Developer Seal: CJB-DEV-2026\n"
                 f"{input_digest}  {paths['events'].name}\n"
                 f"{hashlib.sha256(truth).hexdigest()}  {paths['oracle'].name}\n"
                 f"{report_digest}  {paths['report'].name}\n")
        fd=os.open(str(paths["manifest"]),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        created.append(paths["manifest"])
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            f.write(manifest);f.flush();os.fsync(f.fileno())
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    print(f"{HEADER} | Developer Seal: {SEAL}")
    print("SIMULATED_ENDPOINTS:",args.endpoints)
    print("EVENTS:",len(events))
    print("INVESTIGATION:",report["status"])
    print("CORROBORATED_SEQUENCES:",(report.get("assessment") or {}).get("corroborated_sequences","N/A"))
    print("INPUT_SHA256:",input_digest)
    print("REPORT_SHA256:",report_digest)
    print("NO_NETWORK: YES | NO_HOST_ACTION: YES | NO_TRAINING: YES")
    return 0 if report["status"]=="REVIEW_ONLY" else 3

if __name__=="__main__":
    raise SystemExit(main())
