# Second-incident screen: TC Uwan

**Screen status:** promising source set; not yet admitted as a replay benchmark.

## Candidate evidence

- NDRRMC SitRep #3, dated 9 November 2025 06:00 PHT, is hosted by the AHA Centre archive. The report identifies six road sections and one bridge section, and includes detailed lifeline tables. Its summary reports 43% of affected roads not passable to all vehicle types and 57% one-lane passable.
- The ADRC disaster record lists later NDRRMC reports #8 (10 November), #11 (11 November), #15 (13 November), and #21 (18 November). SitRep #7 is also indexed on the NDRRMC site, but the direct public PDF request returned HTTP 403 during collection; no local copy was created.
- A local copy of SitRep #3 was retrieved from the AHA Centre URL below for artifact verification. Size: 962,219 bytes. SHA-256: `7687C907B6C04060CBD34A37731335A1D39C3BAB67AC28A631F047AEBFB8FD3A`.

## Decision

Uwan is a better next candidate than TC Tino for a second incident because its NDRRMC reports are indexed across multiple days and SitRep #3 has detailed lifeline rows. However, one report cannot establish complementarity. Before creating questions or replay configuration, obtain at least one later primary NDRRMC snapshot, verify both source PDFs locally, and compare named road/bridge/port observations across them. If the later report does not contribute distinct, answer-relevant evidence under a common byte cap, keep Uwan as source-grounded ingestion only and do not claim it tests joint selection.

The immediate next action is to obtain SitRep #7/#8 or #11 from an accessible primary archive, then populate a source manifest and row-level evidence screen. No knowledge-base update, training, or model-quality claim is involved at this stage.

## Sources

- SitRep #3 PDF (NDRRMC-authored, hosted by AHA Centre): https://adinet.ahacentre.org/assets/uploads/supported_doc/20251109-Situational_Report_No__3_for_the_Effects_of_TC_UWAN_2025.pdf
- SitRep #7 listing/direct link (NDRRMC; direct PDF returned HTTP 403 during collection): https://ndrrmc.gov.ph/wp-content/uploads/2025/11/Situational_Report_No_7_for_the_Effects_of_TC_UWAN_2025.pdf
- ADRC disaster record listing subsequent reports: https://web.adrc.asia/view_disaster_en.php?Key=2790&Lang=en

## Scope and limits

This is a source availability and feasibility screen, not an annotated benchmark or experiment. Report as-of timestamps are not assumed to equal public posting times. No policy was replayed and no finding about adaptive or joint selection is made here.
