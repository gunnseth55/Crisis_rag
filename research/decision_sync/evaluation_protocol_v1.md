# Decision-sync evaluation protocol v1

> Superseded for pooled scoring by `evaluation_protocol_v2.md`, which requires exact artifact/version/row citation matches. Protocol v1 is retained to document the original pilot scoring rule.

**Scope:** fixed re-analysis of the two-question TC Ramil pilot only. This is not a crisis-safety freshness standard, a general benchmark, or a model-answer evaluation.

## Frozen replay conditions

- Evaluation horizon: 21 October 2025, 06:00 PHT (`2025-10-20T22:00:00Z`).
- Question submission time: 20 October 2025, 08:30 PHT (`2025-10-20T00:30:00Z`).
- Transfer unit: the complete situation-report PDF.
- Shared cap: 1,100,000 application-layer bytes, counting the catalog, each request body, and each transferred PDF. All policies get the same catalog, questions, horizon, and cap.
- Observation time: use the row-level date/time printed for the passability status. Do not refresh an observation just because it appears in a later report.
- Freshness: an observation is eligible when `0 <= horizon - observed_at <= 86,400 seconds`; it is stale when older than 86,400 seconds. This 24-hour window is a pilot convention, not a safety standard.
- Availability: use the report's stated as-of time as a proxy for when the artifact became available. Actual public posting times were not verified. No claim about real-time release latency is allowed.
- Equal-time conflicting values remain unresolved. No unrecorded source preference may break a conflict.

## Annotation and scoring rules

- The evaluator's expected status, expected value, and minimum source stay outside policy inputs and are applied only after replay.
- A gold `answered` item is a **grounded recovery** only when the final status is `answered`, at least one matching cited observation has the expected passability value after case/whitespace normalization, and the citation names the required artifact.
- A gold `pending` item is correct only when the final status is `pending`. A stale, missing, or conflicting observation must not be turned into a current answer.
- Status accuracy is reported over all annotated questions. Answered precision and recall are secondary and must be accompanied by the raw counts. Grounded recoveries are the primary outcome for policy comparison.
- A question with a missing or wrong citation is not a grounded recovery, even if its status or text appears right. Extra citations do not compensate for a wrong value.
- Report the per-question outcomes and transfer sets alongside aggregates. A difference of zero is a tie for this evaluated set, not proof that policies are equivalent in general.

## Comparison and claim limits

- Compare policies only on the same replay conditions above. Report joint-selection gain as `grounded_recoveries(singles_and_pairs) - grounded_recoveries(adaptive_sequential)`.
- The existing Ramil screen has no question requiring complementary files: SitRep #5 contains both target rows, while the older Manglad observation is stale. A tie here is an explicit feasibility finding; joint selection remains a controlled experiment/ablation.
- Do not claim Crisis_RAG retrieval accuracy, language-model accuracy, training benefit, or operational safety from this replay. The replay uses hand-normalized observations and no RAG index or model.
- One independent reviewer must complete `independent_review_packet.md` without seeing the current expected labels first. Any disagreement is recorded and adjudicated before changing annotation version. A rule change requires a protocol version bump and a full replay; do not silently tune rules to improve scores.

## Current annotation implications (for adjudication, not for the blind reviewer)

- Manglad row time: 19 October 2025 09:20 PHT; age at horizon: 44 hours 40 minutes; stale under the frozen rule.
- Junction Abbat-Guingin row time: 20 October 2025 07:58 PHT; age at horizon: 22 hours 02 minutes; fresh under the frozen rule.
- The printed report pages and local artifact hashes are recorded in `source_manifest.json` and `annotations.json`.
