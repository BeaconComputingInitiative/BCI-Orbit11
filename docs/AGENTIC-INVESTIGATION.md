<!-- BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026 -->
# ORBIT11 — Adaptive Investigation v0.1.0

**Status:** read-only engineering candidate, independently testable, production HOLD.

## System boundaries

APOGEE supplies bounded, tamper-evident host events; the candidate also accepts integrity-pinned synthetic JSONL for deterministic offline testing. PARALLAX-style correlation delegates to ORBIT11's existing `bci_neural.reason` rules. The investigator adds an explicit, evidence-dependent planning loop, anonymized case prioritization, fault handling and review-only reporting. LAGRANGE remains shadow/dry-run; PERIGEE is never invoked.

## Eight stages and adaptive behavior

1. Validate source and inventory evidence: count, time coverage, event kinds.
2. Evaluate source/sensor coverage and missing stable process identities.
3. Rank cases by observation pattern, never by inferred intent.
4. Correlate when a same-host candidate exists; otherwise skip with a recorded reason.
5. Assess sufficiency: corroborated *sequence for review*, weak coincidence, or insufficient evidence.
6. Choose follow-up evidence requests based on the current case mix and gaps.
7. Draft non-executable recommendations.
8. Seal a hashed step journal and review-only JSON report.

The action list is immutable. If a tool fails, the report is `DEGRADED_HOLD`, with earlier completed results preserved; if the step budget ends early, the report is `INCOMPLETE_BUDGET_EXHAUSTED`. No error state is silently labeled success. No configuration can directly enable live containment or model training from a report.

## Scope of adaptive intelligence

Adaptation here means conditional task selection and prioritization from observed evidence, **not neural planning or a reinforcement-learning model**. Historical ORBIT11 native neural checkpoints require separate qualification before any use as a planner. User interface and report must disclose this. No synthetic oracle labels are provided to the policy under test.

## Demonstration dataset

The test lab generates 50, 75, 100, 125, 150, 175, or 200 **synthetic** workstation identities. Five scenario categories are present: supported process/network linkage, same-source apparent corroboration, USB/network coincidence, ambiguous update traffic, and sensor coverage gaps. Its truth file is held separately to prevent accidental target leakage. These fixtures are not real endpoint data and do not prove performance on unfamiliar incidents.

## Evidence preservation

Source bytes and computed digest are reported but not modified. Input JSONL requires an exact externally supplied SHA-256, while host history requires every row in the chain to verify. Report output uses a private directory, no overwrite, and a SHA-256 manifest; GUI verifies the report and per-step hash chain. No PII/IP/process path is included in generated case summaries. Use offline copies when auditing a running ORBIT11 SQLite store.

## Deployment and promotion policy

Install source only after CI and manifests pass; use an isolated workspace. Do not arm ORBIT11, enable monitoring or run the investigator on private telemetry without authorization and a privacy review. Promotion requires representative adversarial/benign evaluations, independent ground truth, audited tool interfaces, recovery and safety acceptance, and operator approval.

**Developer Seal:** CJB-DEV-2026  
**File SHA-256:** see root `SHA256SUMS` and component `components/agentic/SHA256SUMS`.
