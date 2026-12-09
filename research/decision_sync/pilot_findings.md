# TC Ramil pilot: initial findings

**Status:** initial 2-question feasibility pilot; single incident; one annotator; no model or Crisis_RAG retrieval used. The replay is now scored against evaluator annotations after policy execution.

## Run setup

- Command: `python -m decision_sync.cli replay --config research/decision_sync/historical_pilot.json --output-dir runs/ramil-historical`
- Reconnect horizon: 21 October 2025, 06:00 PHT (`2025-10-20T22:00:00Z`)
- Common application-byte cap: 1,100,000 bytes
- Transfer unit: complete PDF report
- Freshness rule: road-status observation is eligible for 24 hours; provisional pilot rule
- Catalog candidates: NDRRMC SitRep #3, #4, and #5; #4 is oversized for this window
- Annotation file: `research/decision_sync/annotations.json` (applied post-run; not exposed to policies)

## Observed outcomes

| Policy | Files transferred | Bytes used (including catalog) | Correctly cited recoveries / initial cohort |
|---|---|---:|---:|
| Freshness first | SitRep #5 | 945,697 | 1 / 2 |
| Adaptive sequential | SitRep #5 | 945,701 | 1 / 2 |
| Singles and pairs | SitRep #5 | 945,699 | 1 / 2 |

All policies resolved the Junction Abbat-Guingin question from the named road row and deferred the Manglad question because its row-level observation time was older than the provisional 24-hour limit. The byte differences are request-encoding differences from the policy name; the transferred PDF was the same.

**Joint-selection gain over adaptive sequential: 0 of 2 questions.** This small set has no complementary-file case: SitRep #5 contains both target rows, while SitRep #3 cannot answer the newer Junction question and SitRep #4 exceeds the cap. The result is a natural tie and an important negative feasibility finding for the joint-selection claim. It is not enough data to conclude that joint selection never helps.

For this real incident, joint selection remains a controlled experiment/ablation; the pilot does not justify presenting it as a demonstrated improvement.

The annotation-scored replay is in `runs/ramil-historical-scored/run.json`. All three policies match both annotated statuses (2/2), with one grounded recovery and answer precision/recall of 1.0 on this two-question set. The Junction recovery matches the normalized expected value and cites the required SitRep #5 artifact. The Manglad item correctly remains pending because its row-level observation is stale. These numbers describe agreement with two single-annotator labels; they are not a general accuracy estimate.

During reassessment, the replay now keeps the full original question as the authority and uses the reduced unmet-requirement view only for policy planning. This prevents a partial update from being scored as a complete answer to a multi-requirement question.

The evaluator labels are in `annotations.json`; the machine-readable run is in `runs/ramil-historical/run.json`. Report #5's row timestamp is 20 October 2025 07:58 PHT and its report as-of time is 21 October 2025 06:00 PHT. For the older Manglad row, the table repeats a not-passable report time of 19 October 2025 09:20 PHT. This separation is the reason one question resolves and the other defers.

The original pilot used protocol v1 and artifact-only citation checks. Protocol v2 and annotation version 2 now require exact artifact, version, and row-locator matches. The saved v1 scores are historical and must not be pooled with the v2 evaluation. A second annotator must complete `independent_review_packet.md` without first seeing the current labels, followed by a v2 replay with exact citation scoring. Additional incidents still need screening for true complementary artifacts. This run does not use the local RAG index or claim model answer quality.
