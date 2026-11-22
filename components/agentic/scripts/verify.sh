#!/usr/bin/env bash
# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
# Run tests IF AND ONLY IF all component checksums are valid.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -P)"
cd "$ROOT"
sha256sum --check --strict components/agentic/SHA256SUMS
python3 -B -m compileall -q components/agentic/src components/agentic/tests components/agentic/lab
PYTHONPATH="$ROOT/components/agentic/src${PYTHONPATH:+:$PYTHONPATH}" \
  python3 -B -m unittest discover -s components/agentic/tests -v
printf '%s\n' 'BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026' \
  'AGENTIC SOURCE VERIFICATION: PASS' 'TRAINING: OFF | CONTAINMENT: OFF'
