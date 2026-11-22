#!/usr/bin/env python3
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
"""Offline synthetic enterprise telemetry; no actual endpoints or network traffic."""
from __future__ import annotations
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path

HEADER = "BEACON COMPUTING INITIATIVE"
SEAL = "CJB-DEV-2026"
BASE = datetime(2026, 11, 22, 1, 0, tzinfo=timezone.utc)
SIZES = (50,75,100,125,150,175,200)


def synthesize(count: int):
    if count not in SIZES:
        raise ValueError("endpoint counts must be one of 50, 75, 100, 125, 150, 175, 200")
    events = []
    def emit(host: int, kind: str, second: int, source: str, process_key=None):
        value = {"kind":kind, "ts":(BASE+timedelta(seconds=second)).isoformat(),
                 "context":"lab-net-A", "source":source,
                 "host":f"lab-workstation-{host:03d}",
                 "event_id":f"synthetic-{host:03d}-{len(events):04d}"}
        if process_key:
            value["process_key"] = process_key
        events.append(value)
    for host in range(1,count+1):
        emit(host, "listener", host, "inventory-service")
    # Controlled suspicious sequence: same stable process across two claimed sensors.
    emit(7,"process_suspicious",500,"edr-process","proc-7-boot-1")
    emit(7,"outbound",515,"netflow","proc-7-boot-1")
    # Same source; must NOT be accepted as independently corroborated.
    emit(8,"process_suspicious",550,"single-agent","proc-8-boot-1")
    emit(8,"outbound",560,"single-agent","proc-8-boot-1")
    # Coincident storage + networking; no stable-process join.
    emit(9,"usb_mount",600,"disk-service")
    emit(9,"outbound",602,"netflow")
    # Deliberately plausible benign updater, same two sources. Intent unknown.
    emit(10,"file_write",700,"audit-fs","proc-10-boot-1")
    emit(10,"outbound",710,"netflow","proc-10-boot-1")
    # Sensor gap is explicit and must not be silently converted to normality.
    emit(11,"sensor_gap",740,"coverage-agent")
    events.sort(key=lambda x:(x["ts"],x["host"],x["event_id"]))
    # Independent oracle never passed to investigation model or public input stream.
    oracle={"initiative":HEADER,"developer_seal":SEAL,
            "simulated_endpoint_count":count,"simulated_incident_hosts":[7,8,9,10,11],
            "known_cases":{"7":"controlled_process_network_sequence",
                           "8":"same_sensor_false_corroboration",
                           "9":"usb_network_coincidence_only",
                           "10":"authorized_updater_ambiguity",
                           "11":"missing_sensor_coverage"},
            "source":"synthetic_lab_only","no_live_hosts_or_radio_transmissions":True}
    return events,oracle


def main(argv=None):
    p=argparse.ArgumentParser(description="Offline ORBIT11 50-200 endpoint simulator")
    p.add_argument("--endpoints",type=int,choices=SIZES,default=50)
    p.add_argument("--output-dir",type=Path,required=True)
    args=p.parse_args(argv)
    out=args.output_dir
    if out.is_symlink():
        p.error("output directory symlink denied")
    out.mkdir(parents=True,exist_ok=True,mode=0o700)
    os.chmod(out,0o700)
    events,oracle=synthesize(args.endpoints)
    payload=b"".join((json.dumps(e,sort_keys=True,separators=(",", ":"))+"\n").encode() for e in events)
    ev=out/f"lab-{args.endpoints}-events.jsonl"
    truth=out/f"lab-{args.endpoints}-oracle.json"
    manifest=out/f"lab-{args.endpoints}-SHA256SUMS"
    for path in (ev,truth,manifest):
        if path.exists() or path.is_symlink():
            p.error("output exists; refusing overwrite: "+str(path))
    raw_oracle=(json.dumps(oracle,indent=2,sort_keys=True)+"\n").encode()
    os.umask(0o077)
    for path,raw in ((ev,payload),(truth,raw_oracle)):
        fd=os.open(str(path),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"wb") as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
    lines="# BEACON COMPUTING INITIATIVE\n# Developer Seal: CJB-DEV-2026\n"
    for path,raw in ((ev,payload),(truth,raw_oracle)):
        lines+=f"{hashlib.sha256(raw).hexdigest()}  {path.name}\n"
    fd=os.open(str(manifest),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        f.write(lines);f.flush();os.fsync(f.fileno())
    print(f"{HEADER} | Developer Seal: {SEAL}")
    print(f"SYNTHETIC_ENDPOINTS: {args.endpoints}")
    print(f"EVENTS: {len(events)}")
    print(f"INPUT_SHA256: {hashlib.sha256(payload).hexdigest()}")
    print(f"INPUT_PATH: {ev}")
    print("LIVE_NETWORK_TRAFFIC: NONE")

if __name__=="__main__":
    main()
