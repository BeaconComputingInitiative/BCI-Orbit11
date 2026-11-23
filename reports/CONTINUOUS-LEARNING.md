# BEACON COMPUTING INITIATIVE

Developer Seal: CJB-DEV-2026

## Development release evidence

The ORBIT11 research build adds standing-policy admission, pinned native checkpoint continuation, bounded replay, independent evaluation and an approval-gated shadow registry. The optional user scheduler is supplied as source. Production remains on HOLD.

| Check | Result |
|---|---|
| Standard repository runner | 116 passed, including 36 neural tests. Python parsing and Bash syntax checks passed. |
| Offline investigator suite | 43 passed. |
| Offline investigator lab | All seven synthetic sizes from 50 to 200 endpoints returned `REVIEW_ONLY` and passed artifact hash checks. |
| Continuous-learning CLI | The 50, 100, 150 and 200 endpoint synthetic exercises each qualified a candidate, exercised approved shadow promotion and exact-parent rollback, and verified all generated file hashes. |

The previous `SOURCE-SHA256SUMS` is retained in Git at baseline `8af02cd486aaa21bf0c7043932a2791fd832606f`. Its SHA-256 is `44704a01229426f731214ea6d8d2f3b9cda135d0fe5a20be15c530497797500f`. The development manifests pin the reviewed checkout. The provenance record retains the original neural import digests.

## Remaining qualification

- Run the Docker matrix on an authorized host and verify the scoped lab Dockerfile change and execution as UID 65534. Validate provenance-preserving conversion from lab events to 12-feature neural windows, including the distinction between unknown values and measured zero.
- Exercise the opt-in scheduler in an isolated user session. The separate SATELLITE1 loopback test requires a host that permits socket creation.
- Authenticate endpoints, policy approvals and evidence reviewers. Keep independent custody of audit and checkpoint digests.
- Qualify against approved lineage, independently rotated holdouts and representative confirmed incidents. Synthetic reconstruction results measure reconstruction quality.
- Validate archive rotation, deduplication continuity, legal-hold-aware retention and registry compatibility migrations.
