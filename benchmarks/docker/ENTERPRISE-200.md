<!-- BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026 -->
# Enterprise-200 | Native continuation experiment

**Beacon Computing Initiative | Developer Seal: CJB-DEV-2026**  
**Experiment date:** 2026-11-23 UTC  
**Software fixture:** PASS (reported)  
**Actual 200-container experiment:** EXPERIMENT_HOLD  
**Production:** HOLD

## Scope and outcome

The original engineering report describes authenticated in-process ingestion, native numerical-model training, simulated applied-state recording and a separate evaluator. The native parent and research child were compared on held-out concept observations and normal cohorts. This is not language Transformer training or a production deployment.

| Fixture quantity | Reported count |
|---|---:|
| Logical endpoint identities | 200 |
| Discovery observations | 11,000 |
| Interspersed deviations (included in discovery) | 1,000 |
| Hidden behavioral families | 5 |
| Occurrences per family | 200 |
| Simulated applied-state entries | 1,000 |
| Later verification observations | 5,000 |
| Total discovery + verification observations | 16,000 |

## Reported held-out measurements

Lower values indicate lower reconstruction error or lower simulated excess within the defined synthetic experiment. These measurements are not latency, throughput, production detection rates or results of actual remediation.

| Feature | Native MSE parent → child | Observed log1p excess pre → post |
|---|---:|---:|
| Listener count | 0.3033 → 0.2201 | 0.2935 → 0.0301 |
| USB mount count | 0.3720 → 0.2878 | 0.3179 → 0.0345 |
| Transmit rate (KiB/s) | 0.3339 → 0.2854 | 0.2932 → 0.0308 |
| Process count | 0.3543 → 0.2291 | 0.3000 → 0.0311 |
| Unique remote count | 0.3425 → 0.3020 | 0.2911 → 0.0304 |

Each concept used 50 held-out endpoint observations. Reported concept precision and recall were both 1.00 within this synthetic fixture. Normal-cohort MSE was 0.013088 → 0.012486 on holdout and 0.011505 → 0.011227 on older regression. Reported parent alerts on independently identified normal observations changed from 0% to 0.025%. An unchanged-workload negative control failed the evaluator as intended. No external or independent real-world replication is asserted.

## Runtime and failure evidence

The Docker socket was denied in the sandbox; a second invocation with sudo was blocked by the no-new-privileges setting. Both exited with code 3; the two HOLD reports reportedly passed checksum verification. No experiment clock started and no endpoint container launched in those attempts.

| Requirement | Result |
|---|---|
| 200 concurrently verified Docker endpoint identities | Not demonstrated |
| Real-paced 1,800-second completion gate | NOT_RUN |
| Independent real-runtime application verification | NOT_RUN |
| CPU, RAM, latency, throughput | Not measured in available runtime report |
| Fixture regression suite | 158 tests reported PASS, including eight lab regressions in 12.177 seconds |

Source basis: November 23 Enterprise-200 engineering report supplied by the operator, with aggregate values transcribed and local paths, private source references and credentials omitted. Original JSON metrics, confidence intervals, checkpoints and raw logs were not supplied for independent verification. The reported qualification-report SHA-256 was 5c358a7a873e02d9d24c3a2d9c46bfd39246eece2dbdc89bc2bede27eb65c8ea; the underlying file is not published or independently rehashed here.

**Decision:** fixture engineering results are encouraging within their narrow scope. Actual Docker experiment and production remain HOLD.
