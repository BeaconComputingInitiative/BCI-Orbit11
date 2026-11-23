# BEACON COMPUTING INITIATIVE
Developer Seal: CJB-DEV-2026

## Design and threat model

The existing ordered 12-feature window schema and 12→8→3→8→12 autoencoder are the compatibility contract. Continuation pins the predecessor digest and reuses its log1p, normalization and clipping. The manual path retains its existing initialization and calibration.

A local operator provisions standing policies and a separate evidence review ledger. Endpoint assertions, raw checksums, quarantine records and model predictions cannot classify a window as verified benign. Only full-coverage, gap-free, independently reviewed benign windows qualify for fitting. Incident and unresolved reviews remain distinct. Endpoint enrollment must reflect organizational authority and endpoint consent where applicable.

Exact tenant, enrolled endpoint and approved context mappings constrain replay and fitting. Deduplication binds endpoint and normalized timestamp, with additional content checks across evaluation splits. A deployment should partition correlated observations by collection campaign or temporal block before independent review. Replay is bounded and validation is independent of optimization. Drift, loss and alert-rate changes gate registry qualification. The parent remains recoverable by digest.

Local policy, review and checkpoint pins are trusted operator inputs. SHA-256 detects corruption against a trusted pin and provides no signer identity. A compromised operator account, colluding reviewer or compromised endpoint can still poison evidence. Strong endpoint authentication, signed policy and provenance, reviewer separation and representative evaluation are production prerequisites. All registry states are research-only under the current HOLD.

## Local operation

Run from the repository root using Python 3. The synthetic demonstration uses the same CLI and exercises enrollment, admission, dry-run, training, version inspection, restoration, and, when independently qualified, shadow promotion and rollback.

```sh
demo_dir=$(mktemp -d)
PYTHONPATH=components/neural/src:components/neural/tests python3 -B components/neural/scripts/continuous_demo.py "$demo_dir/example" --endpoints 50
(cd "$demo_dir/example" && sha256sum -c ./*.sha256)
```

Use `PYTHONPATH=components/neural/src python3 -B -m bci_neural.continuous --state PATH --policy POLICY COMMAND`. Keep the state directory private (0700) and the local policy, review and approval files private (0600), owned by the operator. Each registry is bound to one organization, tenant, context and policy ID. Each endpoint maps explicitly to a context. Use distinct registries for other scopes. The canonical SHA-256 in the registry covers compact, sorted-key UTF-8 JSON. Enrollment and exported checkpoint sidecars pin the exact file bytes.

- `enroll CHECKPOINT SOURCE_SHA256 ATTESTATION BASELINE_THROUGH` verifies the archived model bytes and native compatibility. The independent attestation authorizes this checkpoint for the registry scope and supplies an offset-aware timestamp bounding its original data. Pin the hash from a trusted record.
- `admit WINDOWS REVIEWS` takes two JSON arrays of at most 512 envelopes and matching independently corroborated reviews. See the demo files for exact schemas. A review binds its evidence digest, reviewer and dataset role to the window digest. Keep supporting evidence separately under the applicable forensic policy. Fit and evaluation reviewers must be distinct. Labels remain an operator responsibility and are never sourced from model output.
- `dry-run` and `inspect` query the initialized registry. `run` requires at least 16 new verified benign rows, 16 verified benign observations in each independent set and a 15-minute minimum gap between completed candidates. The holdout and replay-regression observations must postdate the attested predecessor cutoff and are never fitted. Training uses up to 256 fresh rows and 128 lineage-deduplicated replay rows from previously qualified runs. The threshold is inherited. Qualification measures holdout improvement, regression bounds, feature drift and alert rate. Incident precision and recall require at least 16 verified incidents per split.
- `promote APPROVAL` moves only the research checkpoint pointer with an operator approval that pins the version, current and target digests, policy and report. `rollback APPROVAL` can restore the immediately previous verified pointer. `restore HASH OUTPUT` creates a separate checkpoint and checksum sidecar without moving the pointer. Production stays on HOLD.
- To revoke all use, atomically replace the policy with a revoked version. To withdraw a specific observation, include its envelope digest in `excluded_window_sha256`. Removed endpoint mappings and expired observations are also excluded. A trainer checks its policy snapshot and current input again before committing. Coordinate policy publication and scheduling under the local operator account for strict cutover.

Transactions serialize writers per registry. An interrupted transaction leaves the prior committed pointer, evidence and history available for retry. The process is bounded by CPU time, address space, wall time and admission limits. At 4,096 retained observations the registry stops admitting new data. Plan a reviewed archive/rotation process before sustained volume, including deduplication continuity and legal hold. This build never purges stored evidence. Failed qualification spends the attempted windows and keeps them out of replay.

The optional user units are supplied as source only. Their defaults expect this package under `~/.local/share/orbit11-continuous/src`, a private registry directory under `~/.local/state/orbit11-continuous` and private policy under `~/.config/orbit11-continuous/policy.json`. An operator can stage the code and the two units under those paths and `~/.config/systemd/user`, verify the CLI manually, and explicitly opt in using `systemctl --user daemon-reload` followed by `systemctl --user enable --now bci-orbital-continuous.timer`. The timer consumes the local queue. Evidence ingestion remains through the separate reviewed CLI.

## Research holds

Fixture identities and locally attested review records need authenticated endpoints, signed policies and independent evidence custody before production use. A local privileged writer can rewrite SQLite and rehash artifacts. Independent hash custody, append-only external audit and approval authentication remain prerequisites. Reused evaluation sets can lead to adaptive overfitting. Require independently rotated cohort-based holdouts and representative incidents before any production qualification. Retention is enforced at eligibility time. Physical retention and archive rotation require legal-hold-aware operator workflows. The scheduler has no integration with live inference, containment or SATELLITE1 uploads.
