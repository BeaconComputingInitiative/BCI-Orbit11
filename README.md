<!-- BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026 -->
# ORBIT11
### Native Computational Intelligence

**BEACON COMPUTING INITIATIVE** · **Developer Seal: `CJB-DEV-2026`**

*A coordinated neural intelligence architecture designed to learn computing behavior, interpret operational language, correlate environmental evidence, and improve through qualified continual learning.*

`RESEARCH SYSTEM` · `CPU-FIRST` · `LOCAL EXECUTION`

> Observe accurately. Preserve faithfully. Analyze transparently. Communicate securely. Act deliberately.

## Latest update | November 24, 2026 — Phase 05

**Engineering PASS · Corpus fitting NOT_RUN · Research admission HOLD · Production HOLD**

The native language-training infrastructure is implemented in the local development environment. Codex reports hash-bound admission, bounded CPU fitting, resumable checkpoints, per-head evaluation, and coordinator dispatch using the shared training lock, including native direct fitting APIs.

| Engineering result | Status |
|---|---|
| Neural and enterprise regressions | 41 passed |
| Coordinator regressions | 7 passed |
| Final integrity manifests | Verified |
| Lock contention, interruption recovery and checkpoint corruption | Fixture tests passed |
| Independent reviews / authorized records / independent holdout records | 0 / 0 / 0 |
| Full-corpus resource qualification | HOLD — fixture benchmark insufficient for worker time budget |
| Live systemd activity | Unverified — sandbox denied queries |
| Language corpus fitting | NOT_RUN |

**Next:** qualify the selected training scope, independently review its supervision, establish a qualified holdout, benchmark resources, and obtain explicit expiring research authorization.

These are operator-reported local engineering results, not independently reproduced GitHub CI results. Private evidence reports, recovery snapshots, datasets and checkpoints are not included in this documentation change. The public source baseline and newer local implementation are distinct.

## What ORBIT11 is

ORBIT11 is an experimental **domain-specialized, multimodal, multi-task neural learning architecture for computing environments**. Its purpose is to model relationships between what a system observes, what an operation means, and what happens as a consequence.

Rather than treating a command, process, network connection or filesystem change as an isolated event, ORBIT11 aims to learn their patterns and relationships, construct contextual representations, and assess whether available evidence supports an explanation.

Cybersecurity is a major application of that intelligence, alongside systems administration, behavioral forecasting, operational analysis and evidence reconstruction. It is not the sole definition of the model.

ORBIT11 is a coordinated, heterogeneous family of seven specialized neural networks: conceptually a neural model cluster. It is not currently a distributed compute cluster, decentralized swarm, or mixture-of-experts model with learned routing. Its language component is a discriminative Transformer encoder, not a text-generating LLM. No external pretrained LLM is required by the design. Learned multimodal reasoning and independently validated operational intelligence remain research objectives.

## Development history | Newest first

| Date (UTC) | Development update |
|---|---|
| 2026-11-24 | Phase 05: native training infrastructure implemented; 48 regression tests reported PASS; corpus fitting NOT_RUN |
| 2026-11-24 | Language supervision review and targeted checksum reconciliation; local manifests and isolated regressions PASS |
| 2026-11-24 | Native language Transformer v0.1.0 installed; engineering and corpus forward-pass fixtures PASS |
| 2026-11-24 | Unified integration v0.1.8 and consolidation v0.1.4; existing coordinator, tokenizer intake and shared training lock |
| 2026-11-24 | 150,000-record synthetic language corpus and reversible 303-token tokenizer structurally qualified |
| 2026-11-24 | Terminal and domain learning, aggregate observation engine and scope consolidation |
| 2026-11-23 | Native continuation and 50–200 synthetic endpoint enterprise labs; 158 software-fixture tests reported PASS; actual Docker experiment HOLD, zero containers launched |
| 2026-11-22 | Adaptive Investigator v0.1.0; 42 local tests, one repository integration test skipped; deterministic, read-only candidate |
| 2026-11-22 | Historical mobile intake candidate; superseded by November 24 scope exclusion |
| 2026-11-20–21 | Kubuntu migration preparation and legacy artifact preservation; historical restoration unverified |
| 2026-11-19 | Historical evidence reconciliation tooling; 18 tests reported, 1,115 records unresolved |
| 2026-11-18 | Read-only evidence integration and native forward inspection; v1.8 adapter, 47 tests reported; runtime isolation HOLD |
| 2026-11-17 | Native contrastive and evidence-sufficiency research; narrow synthetic results, no demonstrated incremental neural benefit over deterministic rules |
| 2026-11-15 | Unified qualification and leakage gates; planning and hypothesis diagnostics failed |
| 2026-11-14 | Original checkpoint and canonical corpus review; no operational promotion |

Detailed chronology: [Developer's Log](DEVELOPERS_LOG.md). The [prior full research record](https://github.com/BeaconComputingInitiative/BCI-Orbit11/blob/8a471dcbe582ea6c2f8a7fb42e7987f888ac0b1c/README.md) preserves earlier metrics, qualification failures, source references and superseded plans.

## Neural architecture

```mermaid
flowchart TD
    A["Environmental observations"] --> B["Numerical feature representation"]
    T["Commands, scripts and operational language"] --> K["Native reversible tokenizer"]
    B --> AE["Autoencoder: anomaly representation"]
    B --> M["Predictive MLPs: behavioral forecasts"]
    K --> E["Transformer encoder: language representation"]
    AE --> F["Multimodal representation interface"]
    E --> F
    M -.-> G["Evidence correlation and contextual assessment — target"]
    F -.-> G
    G -.-> U["Uncertainty, abstention and evidence requirements"]
    C["One learning coordinator"] --> L["Admission and shared training lock"]
    L --> AE
    L --> M
    L --> E
    E --> Q["Evaluation, checkpoint lineage and qualification"]
    Q -.-> C
```

The diagram represents the local design and intended integration, not a verified live execution graph. Dashed lines denote proposed learned integration or feedback. The initial fusion interface concatenates representations; learned fusion remains unqualified.

| Neural component | Structure / objective | Parameters |
|---|---|---:|
| Numerical autoencoder | 12 → 8 → 3 → 8 → 12; reconstruction | 271 |
| Terminal predictor | 44 → 16 → 9; next-category prediction | 873 |
| Domain predictors | Four small MLPs; network, process, system and filesystem targets | 284 |
| Native language encoder | Four-layer multi-task Transformer | 682,356 |
| **Combined architecture** | **Six behavioral networks and one language encoder** | **683,784** |

Counts describe inspected architecture, not a single checkpoint or a demonstrated level of intelligence. Historical unrecovered research models and future learned fusion layers are excluded.

### Language intelligence

| Property | Configuration |
|---|---|
| Architecture | Transformer encoder, CPU FP32 |
| Vocabulary | 303 reversible tokens |
| Context | 512 tokens |
| Embedding width | 128 |
| Transformer layers | 4 |
| Attention heads per layer | 4 |
| Feed-forward width | 256 |
| Prediction outputs | 10 |
| Runtime | Python / PyTorch 2.9.1+debian (local qualification) |

The ten supervised outputs cover outer language, natural language, syntax, execution structure, semantic class, operational domain, ambiguity, embedded language (multilabel), runtime-verification requirement and semantic-pair relation. The 128-dimensional embedding and three-dimensional numerical latent space form the initial 131-dimensional fusion interface. Neither a classification nor an embedding proves operational intent or execution.

### Learning corpus

| Split | Records |
|---|---:|
| Training | 120,000 |
| Validation | 15,000 |
| Test | 15,000 |
| **Total** | **150,000** |

The synthetic corpus contains 35,000 semantic pairs and 185,000 text occurrences. Local checks reported zero exact cross-split text or scenario-family overlap and zero context overflows. Shared template structure limits generalization. The review package covers 1,759 training templates, 73 priority examples and 126 observed label values. No completed independent reviews, authorized language records or independent holdout records exist in the reported state. The language model remains untrained.

## Operational organization

| Division | Responsibility |
|---|---|
| APOGEE | Observation, monitoring, detection |
| PARALLAX | Investigation, interpretation and evidence correlation |
| LAGRANGE | Defensive assessment and reversible response proposals; shadow only |
| PERIGEE | Explicitly authorized security research and evaluation |

The divisions are functional consumers of intelligence, not seven neural models or four independently trained autonomous agents. No active containment or offensive execution is authorized by this README.

SATELLITE1 is excluded from active ORBIT11 architecture, ingestion, source registration, correlation, training and future plans unless expressly reintroduced. Historical records and the separate project are preserved.

## Qualification and research direction

- Establish independent supervision review, frozen holdout, resource qualification and explicit expiring authorization.
- Run bounded, coordinator-managed research fitting with resumable checkpoint lineage.
- Measure per-head accuracy, macro-F1, semantic discrimination, uncertainty and behavioral regressions.
- Qualify learned multimodal representations, evidence sufficiency, contextual assessment and abstention.
- Require independent operational evaluation and separate production authorization before promotion.
- After Stage 8 production qualification, audit the deployed version and remove obsolete files only with verified dependencies, reviewed deletion manifest, recovery backup and post-cleanup requalification.

Training proceeds **if and only if** all applicable integrity, provenance, scope, admission, resource, supervision, authorization and evaluation gates pass. Research PASS does not grant production approval.

## Repository and reproducibility

Current development platform: Kubuntu / Ubuntu Linux. The committed experimental baseline is distinct from newer local development. Validate the committed source without installing or activating services:

```bash
# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
python3 -B scripts/check.py
sha256sum --check --strict SHA256SUMS
```

See [Architecture](docs/ARCHITECTURE.md), [Model card](docs/MODEL-CARD.md), [Getting started](docs/GETTING-STARTED.md), [Validation](docs/VALIDATION.md), [Security](SECURITY.md), [Contributing](CONTRIBUTING.md), [Source provenance](docs/SOURCE-PROVENANCE.json) and [Roadmap](docs/ROADMAP.md). Earlier component documentation describes its historical source revision.

**Integrity:** [SHA256SUMS](SHA256SUMS) records the README digest. Historical SOURCE-SHA256SUMS is retained unchanged. A digest establishes byte identity, not authorization or authenticity. No private telemetry, training data, credentials or checkpoints are published by this change.

**Beacon Computing Initiative | CJB-DEV-2026**
