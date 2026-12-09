# TC Uwan policy-window screen v1

**Screen date:** 2026-12-10  
**Status:** source-availability screen complete; no paired policy window is evaluable.

## Frozen inclusion rules

Apply these rules before running any policy:

1. Both candidates must be NDRRMC effect SitReps for the same incident, with the exact PDF version, report as-of time, and byte size recorded. A report listing or search snippet is not a report artifact.
2. The candidate pair must be available by the replay horizon. The identical complete-PDF transfer unit is used for all policies.
3. Fix the byte cap before viewing policy outcomes. Each PDF plus the shared request/catalog overhead must fit alone; the two transfers together must exceed the same cap.
4. Define a pending question and eligible answer from an exact road/bridge row. The answer must be supported by one candidate only under the frozen observation-freshness rule; repeated stale evidence does not count as eligible evidence.
5. Record artifact ID, report number/version, exact row locator, observation timestamp, expected answer, citation, and expected deferral before replay. If any is missing or ambiguous, exclude the window.
6. A policy tie is counted only for an included window after all policies run from identical starting evidence and retrieve the same outcome. Excluded or unverified windows are not ties.

## Candidate window inventory

The one verified local snapshot is NDRRMC SitRep #3, as of 2025-11-09 06:00 PHT. The ADRC incident record lists the later effect reports below. Each #3-to-later-report pairing was checked as a candidate window, but the later exact PDF and row evidence are not available in the local source set. Therefore artifact sizes, the one-report-only eligible-evidence condition, and the cap condition cannot be established.

| Candidate pair | Later report as-of time | Gate result | Exclusion reason |
|---|---|---|---|
| #3 / #7 | 2025-11-10; exact as-of time not independently verified here | Not evaluable | NDRRMC PDF URL returned HTTP 403 in the prior local collection; no exact PDF/hash/rows. |
| #3 / #8 | 2025-11-10 12:00 PHT | Not evaluable | Listed by ADRC, but no exact PDF/hash/row evidence locally verified. |
| #3 / #11 | 2025-11-11 18:00 PHT | Not evaluable | Listed by ADRC, but no exact PDF/hash/row evidence locally verified. |
| #3 / #15 | 2025-11-13 06:00 PHT | Not evaluable | Listed by ADRC, but no exact PDF/hash/row evidence locally verified. |
| #3 / #21 | 2025-11-18 06:00 PHT | Not evaluable | Listed by ADRC, but no exact PDF/hash/row evidence locally verified. |

The indexed SitRep #8 copy found on Scribd is a local-government report, not a verified NDRRMC effect SitRep version, so it does not satisfy the series inclusion rule. The SitRep #3 bridge observation dated 2025-08-11 also fails incident attribution/freshness and is not used as Uwan evidence.

## Counts and interpretation

- Candidate pairings checked: **5**.
- Pairings satisfying all inclusion rules: **0**.
- Evaluable policy windows: **0**.
- Policy ties: **0 observed / not estimable**. This is not evidence that the policies tie.
- Historical recovery gains: **0 observed / not estimable** for Uwan; no policy replay was run.

This screen adds no historical performance claim. It leaves the previously reported historical byte savings intact as descriptive, review-pending results, and leaves the synthetic controlled cases as the only current evidence of recovery improvement. A future version should rerun the inventory if exact primary PDFs for the later reports become available; it must preserve this frozen eligibility rule and annotate rows before policy outcomes are exposed.

## Source records consulted

- Local source: `source_docs/sitrep_03_2025-11-09.pdf` (NDRRMC SitRep #3).
- ADRC incident record and report index: <https://web.adrc.asia/view_disaster_en.php?Key=2790&Lang=en>.
- AHA Centre hosted SitRep #3: <https://adinet.ahacentre.org/assets/uploads/supported_doc/20251109-Situational_Report_No__3_for_the_Effects_of_TC_UWAN_2025.pdf>.
- NDRRMC SitRep #7 indexed URL (previous direct retrieval returned 403): <https://ndrrmc.gov.ph/wp-content/uploads/2025/11/Situational_Report_No_7_for_the_Effects_of_TC_UWAN_2025.pdf>.
