# Adaptive-selection controlled scenarios

These fixtures are deliberately synthetic. They are behavior checks for the selection loop, not real disaster evidence, knowledge-base evaluations, or model-quality results. The report timestamps, coverage hints, questions, observations, and byte sizes were constructed to isolate two choices.

## Rebuild fixtures

From the repository root:

```powershell
python research/decision_sync/adaptive_scenarios/generate_fixtures.py
```

## Scenario 1: evidence need beats freshness

Two equal-size, individually affordable files compete under a cap that permits only one transfer. The newer file reports unrelated rainfall. The older file contains the pending bridge-status evidence.

Expected behavior: `freshness_first` transfers `newer-decoy` and leaves the question pending; `adaptive_sequential` transfers `older-evidence` and resolves it with the expected value and citation. `singles_and_pairs` is also expected to choose the evidence-bearing file. This isolates selection by known evidence coverage.

Run it:

```powershell
python -m decision_sync.cli replay --config research/decision_sync/adaptive_scenarios/evidence_over_freshness/replay.json --annotations research/decision_sync/adaptive_scenarios/evidence_over_freshness/annotations.json --output-dir runs/adaptive-evidence-over-freshness
python -m decision_sync.cli summarize --run-dir runs/adaptive-evidence-over-freshness
```

## Scenario 2: verify, then replan

Two questions each require two facts. The first useful report resolves Route A and Route B and supplies Sector C; the separate `report-c-final` supplies Sector D. **The Sector C and Sector D facts are jointly required** to answer the Sector question. The newer `report-b-newer` contains Sector C but not Sector D and competes with the useful reports under the same cap, which permits only two of the three downloads. Before the first transfer, all three are affordable candidates. After the first report is verified, its facts are redundant in `report-b-newer`; the selection trace should show only `sector-d` remains unmet, while both `report-b-newer` and `report-c-final` remain affordable. Adaptive selection then fetches `report-c-final`.

Expected behavior: adaptive selects `report-a-multi`, reassesses, then selects `report-c-final` and recovers both questions. Freshness-first selects `report-b-newer` then `report-a-multi`; the two-download cap leaves Sector D unresolved. `singles_and_pairs` selects the same two useful files as adaptive in one planned bundle.

Run it:

```powershell
python -m decision_sync.cli replay --config research/decision_sync/adaptive_scenarios/replan_after_verification/replay.json --annotations research/decision_sync/adaptive_scenarios/replan_after_verification/annotations.json --output-dir runs/adaptive-replan-after-verification
python -m decision_sync.cli summarize --run-dir runs/adaptive-replan-after-verification
```

Each `run.json` stores a `study` block identifying the synthetic basis and a `selection_trace` per policy round: pending question IDs, unmet requirement IDs, candidate artifact IDs, and selected artifact IDs. Interpret differences only as confirmation that these specified behaviors execute as designed.

## Controls

- `single_report_control`: one complete report has both needed facts; the cap allows one download. All three policies should resolve the question from that report, so no pair-specific gain is possible.
- `no_resolving_report_control`: one report has only the road fact and every other available report is unrelated; the bridge fact is absent from the entire catalog. Even with budget for both files, all policies should leave the question pending.

These controls mirror two important real-pilot outcomes: a single sufficient report (Junction Abbat-Guingin in Ramil) and a question that cannot be answered with fresh evidence (Manglad under the pilot's 24-hour freshness window). After retrieving the partial-known report, adaptive and pair selection stop because no remaining report covers the missing bridge fact. Freshness-first may still download the newer unrelated report. These controls prevent the complementarity case from being interpreted as a general claim that bundles are always needed or that a policy should always force an answer.
