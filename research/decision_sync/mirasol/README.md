# Mirasol-Nando-Opong Natablaan reassessment case

This source-grounded case tracks Natablaan Road, K0344+990, across NDRRMC SitReps #10, #17, and #29 hosted by AHA Centre ADInet. It distinguishes a historical reopening observation from current passability.

Run the reviewed snapshots independently:

```powershell
python -m decision_sync.cli replay --config research/decision_sync/mirasol/replay_sitrep_10.json --annotations research/decision_sync/mirasol/annotations_sitrep_10.json --output-dir runs/mirasol-natablaan-sitrep-10
python -m decision_sync.cli replay --config research/decision_sync/mirasol/replay_sitrep_17.json --annotations research/decision_sync/mirasol/annotations_sitrep_17.json --output-dir runs/mirasol-natablaan-sitrep-17
python -m decision_sync.cli replay --config research/decision_sync/mirasol/replay_sitrep_29.json --annotations research/decision_sync/mirasol/annotations_sitrep_29.json --output-dir runs/mirasol-natablaan-sitrep-29
```

Expected result: #10 cannot answer the reopening-time question; #17 and #29 can cite the historical 23 Sep 2025 07:00 PHT reopening observation. Current passability remains pending at #17 and #29 because that row observation is 71 and 143 hours old respectively. The #29 row repeats #17's observation and does not make it fresh.

Each replay has one report candidate, so the policy ties only check the reassessment harness; they do not compare adaptive selection with freshness-first. These are manually normalized source rows, one annotator, and a report-as-of availability proxy. They are a reassessment demonstration, not an adaptive-selection performance result or operational safety claim. The complete source hash/locator inventory is in `source_manifest.json`; the row-level adaptive-selection screen is in `adaptive_evidence_screen.md`. Joint selection remains a synthetic controlled comparison pending real complementary evidence.
