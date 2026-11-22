# BEACON COMPUTING INITIATIVE
**Developer Seal:** `CJB-DEV-2026`

# ORBIT11 ↔ SATELLITE1 telemetry intake · Candidate v0.1.0

**Status: engineering test candidate. Production HOLD.** This ORBIT11 module receives SATELLITE1 Android v0.1.5 data using the published `satellite1.telemetry.v1-candidate` API protocol. It is a **separate quarantined receiver**, not an API secretly embedded in the running APOGEE host service. Local Android evidence collection remains independent of network connectivity. Automatic upload is **OFF** until a device operator enables it.

## Data flow

```text
SATELLITE1 event queue (Android encrypted SQLite)
  └─ HTTPS POST /v1/telemetry/batches (bearer enrollment; exact body and record SHA-256)
       └─ ORBIT11 receiver (schema, identity, timestamp, collision/replay checks)
            └─ Fernet-encrypted quarantine.sqlite3 + durable receipt
                 └─ projection.py (redacted metadata only; read-only)
                      ├─ APOGEE review fields: mobile observation, informational severity
                      └─ PARALLAX review fields: untrusted chronological timeline
                           └─ bridge.py --apply [manual review SHA + approval phrase]
                                └─ ORBIT11 host events chain: informational review metadata
                                     [NO training, NO automatic response, NO cell-tower attribution]
```

## Strict trust boundaries

1. The host may return HTTP 200 **if and only if** device authentication, TLS, exact batch SHA-256, record hashes, and schema validation pass and the encrypted SQLite transaction commits.
2. Any acknowledgment from Android **must** match the exact `batch_sha256`, `accepted_count`, and nonempty `receipt_id`. Retries retain original records. `EXPORT_MANIFEST` is not an intake event.
3. Quarantined phone data is **not** APOGEE's baseline, a verified radio incident, an ORBIT11 model label, or an approved training dataset. A heuristic `SUSPECTED_ROGUE_CELL` is not confirmation of a cell-site simulator.
4. Metadata-only review can enter the host chain **if and only if** an operator reviewed the exact redacted projection digest and explicitly approves importing on a host in dry-run response mode. The bridge never invokes `Engine.scan`, neural inference, `LAGRANGE`, or firewall actions.
5. The raw evidence database and its local encryption key must remain private and backed up together. SHA-256 is integrity checking, not authenticated device attestation or a signature of evidentiary truth.

## Install on your ORBIT11 Kali/Kubuntu workstation

From the **root of an up-to-date verified BCI-Orbit11 checkout**, in a new isolated shell:

```bash
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# Install IF AND ONLY IF source integrity checks pass.
(
  set -e
  sha256sum -c components/satellite1-intake/SHA256SUMS
  python3 -m venv "$HOME/.local/share/bci/venvs/orbit11-satellite1-intake"
  "$HOME/.local/share/bci/venvs/orbit11-satellite1-intake/bin/python" -m pip install \
      -r components/satellite1-intake/requirements.txt
  "$HOME/.local/share/bci/venvs/orbit11-satellite1-intake/bin/python" -m unittest discover \
      -s components/satellite1-intake/tests -v
)
```

**Before enabling a listener**, initialize its separate private state. The initialization prints the enrollment token **once**. Store it in your password manager or another private location; do not paste it into tickets, chats, GitHub, screenshots, or shell history. It cannot be recovered from the stored token hash; re-enrollment requires planned rotation.

```bash
# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
VENV="$HOME/.local/share/bci/venvs/orbit11-satellite1-intake"
STATE="$HOME/.local/share/bci/orbit11-satellite1-intake"
"$VENV/bin/python" components/satellite1-intake/orbit11_receiver.py \
  --state-dir "$STATE" --init-state
```

**TLS is mandatory for serving.** Configure a real private certificate trusted by Android, with matching hostname, e.g. a vetted Tailscale HTTPS setup. Never bypass TLS or expose the service to a public wildcard bind without separate network access controls. Example for a protected loopback-forwarded service with the verified certificate and key paths supplied by the operator:

```bash
# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
"$VENV/bin/python" components/satellite1-intake/orbit11_receiver.py \
  --state-dir "$STATE" --serve --bind 127.0.0.1 --port 8765 \
  --tls-cert /ABSOLUTE/PATH/TO/TRUSTED-CERT.pem \
  --tls-key /ABSOLUTE/PATH/TO/PRIVATE-KEY.pem
```

A loopback bind will not accept direct Android phone connections; provide a separately configured authenticated private forwarding path or bind to an explicitly secured tailnet interface. Do not use guessed tailnet IPs or turn off certificate verification. In SATELLITE1's enrollment UI, enter the full URL `https://<trusted-host>/v1/telemetry/batches` and one-time token. Test one upload; the phone should log `ORBIT11_RECEIPT_VERIFIED`, and the server should record the batch receipt.

## Review and optional host-chain handoff (non-production)

Read-only, **redacted** projection; source quarantine is not mutated:

```bash
# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
"$VENV/bin/python" components/satellite1-intake/projection.py \
  --state-dir "$STATE" --output "$HOME/BCI/Reports/SATELLITE1-review.jsonl"
sha256sum "$HOME/BCI/Reports/SATELLITE1-review.jsonl"
```

Examine the redacted metadata and retain its digest. Run the bridge in preview mode first using an **isolated review copy** of the ORBIT11 host state (not a live, armed responder):

```bash
# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
"$VENV/bin/python" components/satellite1-intake/bridge.py \
  --state-dir "$STATE" --orbital-home "$HOME/BCI/Review/orbit11-satellite1-host"
```

To import these informational metadata events, you must explicitly add all of `--apply`, `--review-sha256 <the exact manually reviewed digest>`, and `--confirm APPROVE-REDACTED-SATELLITE1-IMPORT`. The bridge enforces an unbroken destination host hash chain, dry-run response mode and unique source IDs. Each import appends only `satellite1-review-metadata` with severity `info`. Re-run of the same events is idempotent.

**Do not apply the bridge to a production/armed host or treat its timeline as independent corroboration.** Keep the host integration isolated until the exact running ORBIT11 service has been tested for concurrency, retention, audit, recovery and privacy.

## Test and report

```bash
# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
python3 -m unittest discover -s components/satellite1-intake/tests -v
sha256sum -c components/satellite1-intake/SHA256SUMS
```

Tests use **synthetic records and a loopback-only HTTP fixture**; they do not connect to the mobile device. Full TLS and Samsung-to-ORBIT11 Tailscale integration, credentials lifecycle/rotation, device attestation, server restart, backup and production readiness remain **HOLD**. Existing ORBIT11 host/provenance source is unchanged by adding this component.
