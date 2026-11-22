<!-- BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026 -->
# ORBIT11 / SATELLITE1 secure telemetry bridge

**Developer Seal:** `CJB-DEV-2026`  
**Engineering version:** `0.1.0-candidate`  
**Status:** candidate built; production **HOLD**; training **HOLD**; automatic containment **HOLD**.

## Components and responsibilities

- **SATELLITE1 Android v0.1.5:** Locally authorized cellular, geolocation and Wi-Fi observations; encrypted event queue; opt-in HTTPS sender. It does not establish an actual false tower.
- **ORBIT11 SATELLITE1 receiver:** Mandatory verified TLS, bearer token, strict NDJSON format with exact SHA-256, encrypted SQLite quarantine, idempotent durable receipts.
- **APOGEE:** In review mode, can receive a sanitized metadata-only `satellite1-review-metadata` event from a separately approved import. No baseline poisoning and no raw device location in host events.
- **PARALLAX:** Gets untrusted timestamp and evidence reference for subsequent independent corroboration; no unsupported assertion of tower authenticity, attack or victim identity.
- **LAGRANGE/PERIGEE:** No new runtime capability, no execution, and no change in approval gates.

## Event schema and integrity

SATELLITE1 `UploadWorker.kt` sends `POST /v1/telemetry/batches` as `application/x-ndjson` with `Authorization: Bearer`, `X-BCI-Developer-Seal` and `X-BCI-Batch-SHA256`. The receiver verifies each canonical wire-format SHA as implemented by `EvidenceStore.kt`, and rejects duplicates with conflicting bytes. Signed application delivery and the TLS peer are **not** cryptographic proof of a tower's existence or ownership.

## Qualification matrix

| Gate | Candidate result |
| --- | --- |
| Original standalone receiver tests | PASS (10 isolated tests) |
| Redaction and encrypted quarantine projection | PASS (6 synthetic tests) |
| Audit-chain bridge behavior | PASS (4 tests with local host-store interface stand-in) |
| Actual archived SATELLITE1 export wire format | PASS (16 records, offline validation only; sensitive bytes not committed) |
| Actual host-store repository integration | Requires checkout / CI run |
| Public repository code publication | Requires commit verification |
| Native Samsung-to-ORBIT11 HTTPS receipt | NOT RUN |
| Real Tailscale/TLS, device enrollment and revocation | NOT QUALIFIED |
| Neural training and autonomous containment | HOLD |

## Security decisions

- The server never exposes plaintext phone telemetry in HTTP response, console log, or APOGEE chain; the ciphertext lives only in protected local quarantine state.
- `projection.py` excludes coordinates, cell identities, SSIDs and carrier identifiers, and labels all findings `QUARANTINED_UNCORROBORATED`.
- Host chain integration is deliberately a **manual, review-only step**, not a live automatic data feed. App telemetry cannot disable ORBIT11's evidence gate or activate a firewall policy.
- A SHA256SUMS manifest is provided for every new component file. Developer Seal identifies the provenance convention but is **not** a cryptographic signing certificate.

See [`components/satellite1-intake/README.md`](../components/satellite1-intake/README.md) for complete installation and test procedures.