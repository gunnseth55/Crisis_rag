# Historical decision-sync pilot: TC Ramil

This is a small source-grounded feasibility pilot, separate from `knowledge_base/` and the LanceDB index. The artifacts are NDRRMC-authored situation reports retrieved from the AHA Centre archive. The archive is the hosting source; NDRRMC is the report publisher.

## What is included

- Three dated NDRRMC situation report PDFs (#3, #4, #5) in `source_docs/`.
- `source_manifest.json`: source URL, report timestamp, UTC conversion, local file size, SHA-256, extraction details, and table locators.
- `historical_pilot.json`: two manually normalized road-status questions and their candidate evidence observations. It runs through the same replay CLI as the synthetic fixture.
- `annotations.json`: evaluator-side expected statuses and citations, kept separate from catalog metadata and policy inputs.
- `feasibility_screen.csv`: an initial hand-audited screen for meaningful transfer choices.
- `evaluation_protocol_v1.md`: frozen rules for re-analysis of this Ramil pilot.
- `independent_review_packet.md`: blind source-row review form for a second annotator.
- `claim_criteria.md`: prospective rules for interpreting adaptive, joint-selection, tie, and synthetic-fixture results.
- `adaptive_scenarios/`: two explicitly synthetic controlled cases for evidence-first selection and post-verification replanning, plus single-report and unresolvable controls. They are behavior checks, not added historical evidence.

## Run the historical pilot

From the repository root:

```powershell
python -m decision_sync.cli replay --config research/decision_sync/historical_pilot.json --output-dir runs/ramil-historical
python -m decision_sync.cli summarize --run-dir runs/ramil-historical
```

To score the replay against the evaluator labels after all policies finish (labels are not visible to policy selection):

```powershell
python -m decision_sync.cli replay --config research/decision_sync/historical_pilot.json --annotations research/decision_sync/annotations.json --output-dir runs/ramil-historical-scored
```

The resulting `run.json` includes per-policy status accuracy, answered precision/recall, exact normalized answer-value checks, required-artifact citation checks, and grounded recovery count. Pending gold labels are scored on status only.

## Mirasol Natablaan reassessment

The Mirasol-Nando-Opong reports add a real-source reassessment case for Natablaan K0344+990. See `mirasol/README.md` for the frozen replay commands, source manifest, snapshot annotations, and the row-level screen for an adaptive-versus-freshness historical case. The current screen found no qualifying historical policy-separation opportunity in SitReps #10, #17, and #29 under the 24-hour road-status rule; joint selection remains a synthetic comparison.

## Controlled adaptive-selection behavior checks

These synthetic cases isolate the two intended adaptive behaviors and log a per-round `selection_trace`:

```powershell
python research/decision_sync/adaptive_scenarios/generate_fixtures.py
python -m decision_sync.cli replay --config research/decision_sync/adaptive_scenarios/evidence_over_freshness/replay.json --annotations research/decision_sync/adaptive_scenarios/evidence_over_freshness/annotations.json --output-dir runs/adaptive-evidence-over-freshness
python -m decision_sync.cli replay --config research/decision_sync/adaptive_scenarios/replan_after_verification/replay.json --annotations research/decision_sync/adaptive_scenarios/replan_after_verification/annotations.json --output-dir runs/adaptive-replan-after-verification
```

See `adaptive_scenarios/README.md` for the expected policy choices and the synthetic-data limits.

The byte cap is 1,100,000 application-layer bytes. The PDF is the transfer unit. Report #4 is too large for that window; reports #3 and #5 fit individually, but not together. Report #5 contains both the newly reported Junction Abbat-Guingin closure and the older Manglad bridge record.

## Interpretation limits

This is a manually extracted, single-incident pilot, not a validated benchmark. The report “as of” time is used as an availability-time proxy because the actual public posting time was not established. Each road row also has its own “date reported”; those values are retained as observation times. A 24-hour freshness window is a provisional pilot choice, not a safety standard. It makes the older Manglad row stale at the replay time while the newer Junction Abbat-Guingin row remains eligible. It must be frozen or changed before any final evaluation and disclosed.

The first screen finds real named-segment evidence and a natural constrained-transfer decision, but no evidence yet that two independent report files are needed together to answer one question. In these snapshots, the latest report contains both target rows. This Ramil set can test real-source ingestion, citation, staleness, and single-update selection; by itself it does not support a claim that joint selection beats adaptive sequential retrieval. Keep pair selection as a controlled experiment unless a broader screen finds genuine complementary artifacts. The current re-analysis uses the frozen rules in `evaluation_protocol_v1.md`; the remaining human step is the independent review packet.

Redistribution terms for these PDFs were not established during collection. They are retained locally for analysis; confirm permission before publishing or redistributing them. No personal casualty details are copied into derived records.
