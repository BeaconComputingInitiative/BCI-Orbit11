# BEACON COMPUTING INITIATIVE
**Developer Seal:** `CJB-DEV-2026`  
**Component:** ORBIT11 Autonomous Investigator v0.1.0  
**Status:** research engineering candidate; local read-only; production/training/containment **HOLD**  
**SHA-256:** `components/agentic/SHA256SUMS`

## Objective

An **evidence-adaptive, bounded investigation workflow** that reads hash-verified JSONL or a verified ORBIT11 host SQLite event chain, picks its next permitted analysis stage from the available evidence, and issues a redacted, independently hash-verified report. It does not send telemetry, ask an LLM to execute commands, learn from cases, remediate automatically, or label an attack as confirmed. This is an engineered first step toward model-assisted investigations, **not a trained autonomous neural agent**.

## Core architecture

```text
APOGEE host event hash chain (READ ONLY)     ORBIT11 verified synthetic JSONL
           |                                           |
  validate every event hash                 verify exact input SHA-256
           +------------------+------------------------+
                              v
                  strict evidence schema
                              v
            immutable tool allowlist + step/time budget
                              v
              inventory -> sensor coverage -> triage
                              v
                 conditional correlation (existing
                 bci_neural.reason deterministic rules)
                              v
                  evidence-sufficiency assessment
                              v
                  adaptive review-only followups
                              v
             non-executable recommendations + report
                              v
                 JSON report + .sha256 sidecar
                              |
                 review in PyQt6 mission console

  EXCLUDED: network calls, privileged commands, training, containment.
```

## Intelligent adaptation without ungrounded autonomy

- **Host-scoped case ranking** separates observations, process/network relationship candidates, USB/network coincidence, and sensor gaps. The ranking expresses investigative priority, **not maliciousness probability**.
- **Evidence-aware dispatch:** no eligible same-host candidate means correlation is explicitly skipped (`SKIPPED_NO_PAIR`). Eligible pair means the existing deterministic ORBIT11 rule module is consulted, not a reimplemented threat rule.
- **Adaptive follow-ups:** case mix selects requests for independent process ancestry, change records, network-flow or DNS context, removable-media transfer auditing, and sensor recovery. All requests are suggestions requiring authorization.
- **Abstention first:** different claimed source labels are not cryptographic sensor independence; an observed process/network sequence does not establish compromise, exfiltration, or malicious intent.
- **Eight-stage bounded state machine:** each stage executes if and only if its predecessor gates and allowlist constraints pass. A budget shortage is `INCOMPLETE_BUDGET_EXHAUSTED`, an analysis failure is `DEGRADED_HOLD`, and only all eight completed stages produce `REVIEW_ONLY`.

## Robust failure handling

1. **Source gate:** supplied SHA-256 must match the exact regular-file bytes; no symlinks, oversized data, malformed timestamps, duplicate JSON keys, duplicate IDs or unknown event types.
2. **Read-only host gate:** SQLite opened with `mode=ro`, `query_only=ON`, bounded historical event count; every chain hash checked before projecting redacted metadata. No call to `Engine.scan`.
3. **Tool gate:** no runtime-supplied tool IDs, shell strings, external domains, arbitrary Python code, or response execution. Tool failures are converted into sanitized reason codes. The unfinished report retains earlier completed stage hashes and fails closed.
4. **Resource gate:** at most 512 input events (2 MiB), at most eight analysis steps, and a configurable cooperative deadline (default 10 seconds, permitted 0.1–60). **Not a hard kill switch** for arbitrary plugins; arbitrary plugins are not supported.
5. **Output gate:** report and independent `.sha256` sidecar created with `O_EXCL` under private `0700` output directory; no clobber; reverse cleanup on failure. GUI verifies file hash, manifest and the full step-hash chain before displaying it.
6. **Conservative result gate:** `model_inference_executed=false`, `neural_training_eligible=false`, `automatic_containment_authorized=false`, `production_qualified=false` in all reports.

## Install and verify on Kali/Kubuntu (from BCI-Orbit11 repository root)

Requires Python 3.11+ (standard library). The GUI optionally needs PyQt6. Docker is optional.

```bash
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# Verify IF AND ONLY IF the source manifest matches.
(
  set -e
  cd "$HOME/BCI/Projects/BCI-Orbit11-Intake" || exit 1
  bash components/agentic/scripts/verify.sh
)
```

### Run the local enterprise challenge (50–200 simulated endpoints)

```bash
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# Network: DISABLED; host changes: NONE.
(
  set -e
  cd "$HOME/BCI/Projects/BCI-Orbit11-Intake" || exit 1
  OUT="$HOME/BCI/Reports/ORBIT11/agentic-50"
  mkdir -p "$OUT"
  chmod 700 "$OUT"
  PYTHONPATH="components/agentic/src:components/neural/src" \
     python3 -B components/agentic/lab/run.py --endpoints 50 --output-dir "$OUT"
  (cd "$OUT" && sha256sum -c lab-50-SHA256SUMS && sha256sum -c lab-50-investigation.json.sha256)
)
```

For additional lab sizes, use 75, 100, 125, 150, 175, or 200, each with a **new private output directory**. Oracle truth labels are placed in a *separate* file and never supplied to the investigation engine. Results cannot be used as real-world calibration.

### Docker isolated challenge

```bash
# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
# Run IF AND ONLY IF Docker is installed and you authorize local image building.
cd "$HOME/BCI/Projects/BCI-Orbit11-Intake/components/agentic/lab"
mkdir -p reports && chmod 700 reports
BCI_UID="$(id -u)" BCI_GID="$(id -g)" ENDPOINTS=50 docker compose up --build --abort-on-container-exit
```

The container has **no network**, no Linux capabilities, a read-only root filesystem, limited CPU/RAM/PIDs and explicit output mount. Review `compose.yaml` before running; Docker image pulls during the **build** may require internet connectivity, unlike the runtime. Output directory is private and outputs are never overwritten.

### Investigate a verified JSONL source directly

```bash
# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
# Supply a SHA independently verified before calling the agent.
PYTHONPATH="components/agentic/src:components/neural/src" \
python3 -B -m bci_orbit11_agent \
  --input /ABSOLUTE/PATH/EVIDENCE.jsonl \
  --input-sha256 YOUR_VERIFIED_64_HEX_SHA256 \
  --output /ABSOLUTE/PRIVATE/DIRECTORY/unique-report.json
```

Do not use private phone exports as agentic training data. For real ORBIT11 host evidence use `--host-db /path/to/ORBITS_LOCAL_COPY.sqlite3` only after reviewing source scope and permissions. Never point the bridge at an armed responder database during qualification.

### Review report in the GUI

```bash
# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
python3 -m venv "$HOME/.local/share/bci/venvs/orbit11-agentic-ui"
"$HOME/.local/share/bci/venvs/orbit11-agentic-ui/bin/python" -m pip install PyQt6
"$HOME/.local/share/bci/venvs/orbit11-agentic-ui/bin/python" components/agentic/gui.py
```

The GUI opens only a verified `.json` plus `.json.sha256`, displays stages and ranked anonymized cases, and contains no execution or training controls.

## Qualification

- Synthetic unit, negative and failure-injection tests: `python3 -B -m unittest discover -s components/agentic/tests -v`
- Existing ORBIT11 deterministic neural policy is exercised when the full repository checkout provides `components/neural/src`.
- All seven endpoint counts are exercised in the repository CI workflow. An offline local source overlay may skip the real neural module test until merged into the full repository.
- No live network, agentic learned planning, calibrated confidence score, production authorization, or self-directed containment is claimed.

See [`docs/AGENTIC-INVESTIGATION.md`](../../docs/AGENTIC-INVESTIGATION.md) and [`docs/THREAT-MODEL.md`](docs/THREAT-MODEL.md).
