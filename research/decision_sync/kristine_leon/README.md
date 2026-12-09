# Kristine–Leon source addition

Two NDRRMC situation reports were added to the root `knowledge_base/` for source-grounded retrieval and a repeated-observation case:

- `ndrrmc_kristine_leon_sitrep_29_2024.pdf` — downloaded from the AHA Centre ADInet archive. The report header states 5 November 2024, 08:00 PHT. The Rizal–Sto. Tomas Overflow Bridge row is on local PDF page 188. It reports passable to all vehicle types at 25 October 2024, 16:00, after a not-passable observation at 24 October 2024, 09:30; remarks: flooded.
- `ndrrmc_kristine_leon_sitrep_35_2024.pdf` — downloaded from the AHA Centre ADInet archive. The archive filename is dated 11 November; the report header states 10 November 2024, 08:00 PHT. The same bridge row is on local PDF page 191 and repeats the same closure and reopening observation times.

The shared bridge row is suitable for testing repeated observations and citation flexibility. It does not by itself separate answer recovery policies. The report's stated as-of time and the archive filename date are kept distinct.

## Repeated-observation replay

`replay.json` is a machine-readable, two-question fixture using the full SitRep #29 and #35 PDFs as transfer units. Both candidate reports fit individually under the shared 9,700,000-byte cap, but the pair does not. The report header as-of time is the availability proxy; the exact versions and source row locators are in the catalog and observations. `annotations.json` locks the historical reopening answer, accepts either exact report/version/row citation, and expects current passability to remain pending because both reports repeat a 25 October observation at the 10 November horizon.

The source rows and expected labels received a blind source-only check by a separate AI reviewer with no access to the annotations, fixture, or policy outputs. The review record is in `independent_review.md`; no human review has been performed.

Run all five policies and apply the per-case evaluator labels after replay:

```powershell
python -m decision_sync.cli replay --config research/decision_sync/kristine_leon/replay.json --annotations research/decision_sync/kristine_leon/annotations.json --output-dir runs/kristine-leon-repeated-v1
python -m decision_sync.cli summarize --run-dir runs/kristine-leon-repeated-v1
```

The expanded predeclared cap sweep is documented in `../policy_baseline_sweep_findings_v1.md`; it compares smallest-PDF-first and frozen evidence ranking as well as the original policies. The historical labels are still pending blind human review, so keep these per-case results descriptive and do not pool them.

The initial three-policy run recovered the same historical reopening time with an exact allowed citation and kept current passability pending (2/2 statuses correct, 1 grounded recovery). Freshness-first downloaded #35 and used 9,553,136 bytes; adaptive sequential downloaded #29 and used 9,369,247 bytes; singles-and-pairs downloaded #29 and used 9,369,245 bytes. The transfer difference reflects the smaller older PDF, not an answer-recovery advantage. This is a repeated-evidence reassessment control, not evidence that adaptive selection improves recovery.

## Sources

- [SitRep #29, AHA Centre ADInet](https://adinet.ahacentre.org/assets/uploads/supported_doc/20241105-SitRep_No._29_for_Combined_Effects_of_TCs_KRISTINE_and_LEON_2024.pdf)
- [SitRep #35, AHA Centre ADInet](https://adinet.ahacentre.org/assets/uploads/supported_doc/20241111-SitRep_No_35_for_Combined_Effects_of_TCs_KRISTINE_and_LEON_2024-%281%29.pdf)
