# Test Results Record

## Natablaan PDF tests — 2026-12-29

### Run details

- Date: 2026-12-29
- Command: `python -m unittest tests.test_natablaan_pdf -v`
- Result: **1 passed, 1 failed**

## Individual tests

| Test | Result | What it checks |
|---|---|---|
| `test_replay_finds_and_cites_reopening_but_defers_stale_passability` | **PASS** | Runs the SitRep #29 comparison and checks that the reopening time is recovered with a correct minimum citation, while stale passability is left pending. |
| `test_citation_tracks_row_when_pdf_page_moves` | **FAIL** | Inserts the SitRep #17 target page into a new two-page PDF and expects the extractor to still find the row. The extractor instead uses the configured PDF page 72 and raises `ValueError` because the test PDF only has two pages. |

## Failure output

```text
ValueError: SitRep #17 has no PDF page 72.
```

## Notes

The failing test currently describes behavior the implementation does not provide. `extract_observations()` reads the configured page in `REPORTS`; it does not search the PDF for the target table if that table has moved. To make this test pass as written, the extractor needs page discovery. Alternatively, revise the test to cover the current fixed-page behavior.

This record captures the run above. Update it after the extractor or test changes and rerun the command.

## Natablaan PDF tests — 2026-12-31

### Run details

- Command: `python -m unittest -b tests.test_natablaan_pdf -v`
- Result: **2 passed, 0 failed**
- Fixes verified: `extract_observations()` now keeps the catalog entry and PDF bytes as positional arguments, accepts `road_identifier` and `locality` as keyword-only parameters, and searches all pages for the requested row. The test passes the new keywords too.

| Test | Result |
|---|---|
| `test_citation_tracks_row_when_pdf_page_moves` | **PASS** |
| `test_replay_finds_and_cites_reopening_but_defers_stale_passability` | **PASS** |

## Natablaan PDF tests — 2026-12-31 (road-cell matching)

### Run details

- Command: `python -m unittest -b tests.test_natablaan_pdf -v`
- Result: **5 passed, 0 failed**
- Behavior verified: road names are assembled only from words inside the road-name column, normalized for capitalization and en dashes, and compared as complete cell strings. Multiple matching rows produce no evidence and log an ambiguity warning.
- SitRep #29 inspection: two `Natablaan` cells contain `Sta. Lucia-Salcedo Road`; in the local PDF both are on PDF page 121. PDF page 122 has no `Natablaan` row.

## Decision-sync UI row inspector — 2027-01-01

- Added a PDF row match inspector to the Decision-sync replay page. It accepts a road-cell search and locality, then shows each visible report's match outcome, PDF page, printed page, road cell, status cell, and full row text.
- Ambiguous reports explain that they contribute no evidence and that the question stays pending unless another report supplies eligible evidence. The inspector is diagnostic and does not change the replay inputs.
- Verification: `python -m unittest -b tests.test_natablaan_pdf -v` — **5 passed**; `python -m py_compile decision_sync/natablaan.py ui/app.py` — **passed**.
- Manual diagnostic for `Sta. Lucia–Salcedo Road` + `Natablaan`: SitReps #10 and #17 each have one match; SitRep #29 has two matches on PDF p.121 with conflicting statuses (NPATV and PATV).

## Inspector-to-decision replay — 2027-01-01

- Added an inspected-question decision path on the Decision-sync replay screen. It passes the selected report horizon, road cell, and locality to `run_inspected_question()`, which uses the existing `evaluate_question()` status conventions.
- Ambiguous rows stay visible as candidates but are excluded from observations. The decision is `pending`, its requirement reason is `ambiguous_rows`, and citations are empty.
- `python -m unittest -b tests.test_natablaan_pdf -v` — **7 passed**.
- `python -m py_compile decision_sync/natablaan.py ui/app.py tests/test_natablaan_pdf.py` — **passed**.
- Verified route-name case: `pending`, reason `ambiguous_rows`, 0 citations.
- Verified K0344+990 case: reopening is `answered` as `2025-09-23 07:00 PHT` with the expected citation; passability is `pending` with reason `stale` and 0 citations.

## Crisis assistant chat routing — 2027-01-01

- Added a narrow `CrisisAgent.run()` route for the known Natablaan/SitRep #29 road-status question. It calls the structured replay decision before triage/retrieval; other questions continue through the existing agent path.
- `python -m unittest -b tests.test_chat_natablaan_routing tests.test_natablaan_pdf -v` — **9 passed**.
- `python -m py_compile phase_three/agent.py decision_sync/natablaan.py ui/app.py tests/test_chat_natablaan_routing.py tests/test_natablaan_pdf.py` — **passed**.
- Chat-handler regression: returned Pending with both NPATV and PATV candidates and PDF p.121, no sources/citations, and `_react_loop()` was not called. An unrelated query still called the normal agent path.

## Natablaan PDF tests — 2026-12-31 (no-match and ambiguity handling)

### Run details

- Command: `python -m unittest -b tests.test_natablaan_pdf -v`
- Result: **4 passed, 0 failed**
- Behavior verified: no matching target row returns `[]`; multiple matching rows raise an explicit ambiguity error instead of selecting a row.

| Test | Result |
|---|---|
| `test_citation_tracks_row_when_pdf_page_moves` | **PASS** |
| `test_multiple_matching_rows_raise_ambiguity_instead_of_choosing` | **PASS** |
| `test_no_matching_target_row_returns_no_observations` | **PASS** |
| `test_replay_finds_and_cites_reopening_but_defers_stale_passability` | **PASS** |

