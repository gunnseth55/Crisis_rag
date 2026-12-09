# Decision-sync evaluation protocol v2

**Scope:** fixed re-analysis of the two-question TC Ramil pilot. This is not a crisis-safety freshness standard, a general benchmark, or a model-answer evaluation. Version 2 applies exact source citation scoring and supersedes protocol v1 for pooled evaluation.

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

- The evaluator's expected status, expected value, and acceptable citation tuples stay outside policy inputs and are applied only after replay.
- A gold `answered` item is a **grounded recovery** only when the final status is `answered`, at least one matching cited observation has the expected value after case/whitespace normalization, and one citation exactly matches an allowed tuple of `artifact_id`, `version_id`, and `locator`.
- Each answerable annotation must contain `valid_citations` with exact tuples. Artifact-only matching is not permitted. A missing version or locator, a different row locator, or an unlisted artifact fails citation scoring.
- A gold `pending` item is correct only when the final status is `pending`. A stale, missing, or conflicting observation must not be turned into a current answer.
- Status accuracy is reported over all annotated questions. Answered precision and recall are secondary and must be accompanied by raw counts. Grounded recoveries are the primary policy comparison outcome.
- A question with a missing or wrong citation is not a grounded recovery, even if its status or answer text appears right. Extra citations do not compensate for a wrong value or an unlisted citation.
- Report per-question outcomes and transfer sets alongside aggregates. A difference of zero is a tie for this evaluated set, not proof that policies are equivalent in general.

## Comparison and claim limits

- Compare policies only on the same replay conditions above. Report joint-selection gain as `grounded_recoveries(singles_and_pairs) - grounded_recoveries(adaptive_sequential)`.
- The existing Ramil screen has no question requiring complementary files: SitRep #5 contains both target rows, while the older Manglad observation is stale. A tie here is an explicit feasibility finding; joint selection remains a controlled experiment/ablation.
- Do not claim Crisis_RAG retrieval accuracy, language-model accuracy, training benefit, or operational safety from this replay. The replay uses hand-normalized observations and no RAG index or model.
- A second **human** reviewer must complete `blind_human_review_packet_v1.md` without seeing current expected labels, the historical evaluation table, AI review records, or policy outputs first. A separate AI source check does not substitute for this human review. Record disagreements and adjudication in a new annotation version rather than overwriting them. Do not pool scores until this review is complete. A change to time/freshness rules requires a further protocol version bump and full replay.

## Current annotation source facts (for adjudication, not for the blind reviewer)

- Manglad row time: 19 October 2025 09:20 PHT; age at horizon: 44 hours 40 minutes; stale under the frozen rule. Source row is SitRep #5, printed p.13/44 (PDF p.14), Maddela row.
- Junction Abbat-Guingin row time: 20 October 2025 07:58 PHT; age at horizon: 22 hours 02 minutes; fresh under the frozen rule. Source row is SitRep #5, printed p.14/44 (PDF p.15), Wasid row; remarks say due to rockfall.
- Exact artifact IDs, version IDs, file hashes, and row locators are recorded in `source_manifest.json`, `historical_pilot.json`, and annotation version 2.

## Review status

The v1 gold labels were visible during the assistant's source-page check. That check confirmed the source row text and locators, but it is not a blind independent review. Annotation version 2 therefore remains single-annotator and non-poolable pending completion of the human packet by a second reviewer.
