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

