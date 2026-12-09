# TC Uwan evidence screen

**Status:** one local report verified; the fixed policy-window screen found five candidate pairs but zero evaluable windows. See [policy_window_screen_v1.md](policy_window_screen_v1.md).

## Verified snapshot

Local artifact: `source_docs/sitrep_03_2025-11-09.pdf` (NDRRMC SitRep #3, report as-of 9 Nov 2025 06:00 PHT). The AHA Centre-hosted extraction exposes its detailed road and bridge table, including:

| Reported location / segment | State in SitRep #3 | Observation time in row | Screen note |
|---|---|---|---|
| AMMOWEG-CABLAHAN (Bunot Section), Ambaguio, Nueva Vizcaya | Not passable to all vehicle types; landslide | 6 Nov 2025 10:35 | Named and recently observed relative to the report. |
| Four FMR segments in Kasibu, Nueva Vizcaya (Biyoy; Kongkong; Barangay Belet; Sitio Amisan; Sitio Upper Maglan) | One-lane passable or not passable, depending on row | 8 Nov 2025 11:43 | Named dated observations; the PDF table has formatting/continuation rows, so these must be manually normalized before annotation. |
| Cabagan-Sta Maria Overflow Bridge, Isabela | Not passable to all vehicle types; swollen river | 11 Aug 2025 14:37 | This date predates Uwan by months and must not be treated as a Uwan-caused or current closure without corroboration. |

The report summary says six road sections and one bridge section; two roads and one bridge are counted as not passable, with four roads previously reported not passable/one-lane passable. This is evidence that a question must name the specific segment and time. Generic "are roads passable?" questions would collapse materially different statuses.

## Cross-update check

The ADRC record lists SitRep #8 (10 Nov), #11 (11 Nov), #15 (13 Nov), and #21 (18 Nov). NDRRMC also indexes SitRep #7. The official SitRep #7 PDF URL returned HTTP 403 during local collection, and the archive links for later reports did not resolve to directly accessible PDFs during this screen. No second snapshot is locally verified, so we cannot yet tell whether later reports:

1. supersede the same segment rows with newer observation times;
2. add a second independently useful segment needed by another question; or
3. simply repeat/compress the same state, producing a genuine policy tie.

Do not count the bridge row as a Uwan closure: its source observation date is 11 Aug. Do not construct an answer-order experiment from summary-level counts. The existing SitRep #3 file alone cannot support adaptive-vs-joint scoring.

## Provisional decision

Uwan remains a candidate, not a benchmark. The next source-gathering step is to obtain a primary copy of SitRep #7/#8/#11 and compare its named rows with #3. A useful order-sensitive question can only be annotated if the two reports have different, timestamp-valid evidence and the question is answerable from one report but not the other (or one changes the adjudicated answer). If all target questions resolve from the latest report, record that as a tie and keep joint selection as a controlled experiment/ablation. If no such row-level difference exists, exclude the incident from the joint-selection claim.

## Sources

- NDRRMC SitRep #3, hosted by AHA Centre: https://adinet.ahacentre.org/assets/uploads/supported_doc/20251109-Situational_Report_No__3_for_the_Effects_of_TC_UWAN_2025.pdf (roads/bridges table, report as-of 9 Nov 2025 06:00 PHT)
- ADRC disaster record listing subsequent NDRRMC reports: https://web.adrc.asia/view_disaster_en.php?Key=2790&Lang=en
- NDRRMC SitRep #7 indexed PDF URL (returned HTTP 403 in direct retrieval): https://ndrrmc.gov.ph/wp-content/uploads/2025/11/Situational_Report_No_7_for_the_Effects_of_TC_UWAN_2025.pdf
