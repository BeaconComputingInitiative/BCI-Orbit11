# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: see components/agentic/SHA256SUMS
# Build IF AND ONLY IF the local manifest and provenance are verified.
FROM python:3.12-slim
WORKDIR /lab
COPY components/agentic/src/ /lab/components/agentic/src/
COPY components/neural/src/ /lab/components/neural/src/
COPY components/agentic/lab/generate.py /lab/generate.py
COPY components/agentic/lab/run.py /lab/run.py
ENV PYTHONPATH=/lab/components/agentic/src:/lab/components/neural/src
USER 65534:65534
ENTRYPOINT ["python", "-B", "/lab/run.py"]
