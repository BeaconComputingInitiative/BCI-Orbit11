<!-- BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026 -->
# ORBIT11 adaptive investigator: threat model v0.1.0

## Trust boundaries

- **Source:** JSONL supplied by an operator or OS host evidence database; file hashes establish data consistency, not source truth or the meaning of security events. Input files may be malicious or ambiguous.
- **Collector:** APOGEE host event hash chain is read-only. A valid chain does not prove sensor independence, clocks or event semantic correctness.
- **Planner:** Immutable, deterministic, no external model API, no arbitrary tool invocation, no OS shell, no power to change endpoint state.
- **Neural module:** Existing `bci_neural.reason.correlate` is an audited deterministic code path. Despite the package name, it does not produce a learned investigation plan.
- **Review:** Local JSON outputs are owner-only 0600 with a SHA-256 sidecar and internally chained stage hashes. SHA-256 sidecars are not asymmetric signatures and can be replaced by anyone with write access to both files.

## Failure and abuse analysis

| Attempt | Mitigation | Residual limitation |
|---|---|---|
| Malformed JSON / duplicate keys / oversized input | Parser rejects; SHA and bounded count required | Source hash still depends on independent trust in expected digest |
| Symlink replacement | `O_NOFOLLOW`, descriptor-based read, output `O_EXCL` | Directory path integrity still relies on private ownership |
| Malformed SQLite / tampered chain | `mode=ro`, full ordered hash verification, bounded row count; `HOLD` | SQLite WAL snapshot timing requires offline review before production |
| Fake independent telemetry | Correlation remains hypothesis, source labels untrusted | Needs trusted sensor attestation and independent oracle |
| Unsupported inference request | Immutable tool allowlist; no arbitrary prompt commands | Deterministic planner is not general intelligence |
| Time/resource exhaustion | Event/byte/case bounds and cooperative time budget | In-process Python cannot hard-preempt arbitrary native extensions; none are installed |
| Log/prompt exfiltration | No secret fields copied into report; strict provenance allowlist | Input filenames printed only by operator commands; terminal history policy remains operator responsibility |
| Falsely asserted success | Completion requires all eight stages; journal is SHA chained | Hash chain detects accidental mutation, not compromise of signing authority |
| Automatic destructive response | No response methods imported or called | Existing ORBIT11 response settings must remain separately gated |

## Policy decisions

A `corroborated_sequence_for_review` is **not** a confirmed compromise or data theft. A sequence is reported if and only if the existing deterministic ORBIT11 rule finds a stable process identity, correct time ordering, common host/context and different *claimed* source labels. Physical source independence is **not established**. Missing evidence yields `INSUFFICIENT_EVIDENCE`. The investigator never modifies baselines, model weights, firewall rules or private phone data.

## Open qualification gates

- Real ORBIT11 instance integration and concurrent WAL snapshots
- Independently attested multi-sensor identity
- Calibrated false-positive and uncertainty measures across novel incident families
- Credential/key lifecycle and report signature policy
- Threat-response recovery tests and explicit operator approval

**Operational status: HOLD.**
