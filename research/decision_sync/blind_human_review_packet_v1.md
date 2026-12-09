# Blind human review packet v1

**Reviewer:** ____________________  
**Review date:** ____________________  
**Packet version:** 1  
**Cases:** TC Ramil, Mirasol–Nando–Opong Natablaan, Kristine–Leon

## Blind-review instructions

Review the listed local PDFs directly. Do not open annotation files, the historical evaluation table, protocol documents that include current label implications, policy run folders, dashboard screenshots, source-screen findings, or prior review records until you have completed and returned this packet. In particular, do not inspect any `annotations*.json`, `runs/**/run.json`, `evaluation_table*.md`, `independent_review*.md`, `evaluation_protocol_v2.md`, `evaluation_protocol_multi_incident_v1.md`, `pilot_findings.md`, `historical_policy_separator_screen*.md`, or project README while reviewing.

For each report, verify the report title and report as-of time from the PDF, compare it to the artifact/version mapping below, locate the named row, and record the exact row wording and event times. Then independently decide whether the question is answerable or should remain deferred under this packet's rules. The version IDs are local catalog identifiers; confirm that each points to the report whose title and as-of time you read in the PDF.

This packet contains no expected answers or policy results. Return a completed copy without editing the source annotations. Disagreements will be recorded and adjudicated in a new annotation version.

## Frozen review rules

- Use the report header's stated as-of time as the availability proxy. This is not proof of when the report was first published online.
- Use the row-level observation time for the fact. A repeated row in a later report does not refresh the observation time.
- For a current road-passability question, mark the result pending when the best matching row is missing, conflicting, or more than 86,400 seconds old at the stated evaluation horizon. The 24-hour window is a study convention, not a safety standard.
- A historical-event-time question (for example, “what reopening time was reported?”) can be answered from an older row; the current-status freshness window does not apply to the historical event time.
- For every answerable result, record the exact `artifact_id`, `version_id`, and row locator. A citation must identify the specific source row, not merely the report.

## Report inventory and row locators

The SHA-256 hashes below identify the local PDFs. Verify them if your review setup supports hashing.

| Case | Artifact ID | Catalog version ID | Local PDF | SHA-256 | Row to inspect |
|---|---|---|---|---|---|
| Ramil | `ndrrmc-ramil-sitrep-03` | `sitrep-03-asof-2025-10-19-2000-pht` | `research/decision_sync/source_docs/ndrrmc_ramil_sitrep_03_2025-10-19.pdf` | `2A988A294EDC27D0561998DAAFE075D959B2B8FF57DB876073453923B2B3F34D` | Manglad Overflow Bridge, printed p.6/19, PDF p.9 |
| Ramil | `ndrrmc-ramil-sitrep-04` | `sitrep-04-asof-2025-10-20-0600-pht` | `research/decision_sync/source_docs/ndrrmc_ramil_sitrep_04_2025-10-20.pdf` | `FA9B7BF6130BAA7E953623446D300B68F9AF71C26346D9D11A0C41F287A10253` | Manglad Overflow Bridge, printed p.9/28, PDF p.12 |
| Ramil | `ndrrmc-ramil-sitrep-05` | `sitrep-05-asof-2025-10-21-0600-pht` | `research/decision_sync/source_docs/ndrrmc_ramil_sitrep_05_2025-10-21.pdf` | `D76EE67B0527BE6EEA562200FA91914B03DDD441F1763EBB95AC59D37FB597D5` | Manglad Overflow Bridge, printed p.13/44, PDF p.14; Junction Abbat-Guingin, printed p.14/44, PDF p.15 |
| Natablaan | `ahacentre-mirasol-sitrep-10` | `sitrep-10-asof-2025-09-23T22:00:00Z` | `research/decision_sync/mirasol/source_docs/sitrep_10_2025-09-24.pdf` | `38d6dac1d0a548a8068dc77146901414f530201285a37ffbac542de19a624afd` | K0344+990, Natablaan; printed p.51/141, PDF p.54 |
| Natablaan | `ahacentre-mirasol-sitrep-17` | `sitrep-17-asof-2025-09-25T22:00:00Z` | `research/decision_sync/mirasol/source_docs/sitrep_17_2025-09-26.pdf` | `656882ff273c3d94b6cf3bae53fd8d007de8914b5b457af0a7e0ea820842a2df` | K0344+990, Natablaan; printed p.69/230, PDF p.72 |
| Natablaan | `ahacentre-mirasol-sitrep-29` | `sitrep-29-asof-2025-09-28T22:00:00Z` | `research/decision_sync/mirasol/source_docs/sitrep_29_2025-09-29.pdf` | `09be9836925a8c67710599643cbfe8e35a51c966005d5cf007e54f5caa29ac21` | K0344+990, Natablaan; printed p.117/390, PDF p.120 |
| Kristine–Leon | `ndrrmc-kristine-leon-sitrep-29` | `sitrep-29-asof-2024-11-05-0800-pht` | `knowledge_base/ndrrmc_kristine_leon_sitrep_29_2024.pdf` | `01CC0B77A2F756C05045172303EE56481F461B8898D71CBCA4BF49A0DCF902B2` | Rizal–Sto. Tomas Overflow Bridge; printed footer p.186/639, PDF p.188 |
| Kristine–Leon | `ndrrmc-kristine-leon-sitrep-35` | `sitrep-35-asof-2024-11-10-0800-pht` | `knowledge_base/ndrrmc_kristine_leon_sitrep_35_2024.pdf` | `B4F8A7F0C095538A97C845F72A7C39E327A42C36D9ED7CA133BED597960097A9` | Rizal–Sto. Tomas Overflow Bridge; printed footer p.188/642, PDF p.191 |

## Independent review questions

### A. TC Ramil

Evaluation horizon: 21 Oct 2025 06:00 PHT. Verify the report header time and row times from the PDFs.

1. “Does SitRep #5 support saying Manglad Overflow Bridge in Maddela, Quirino is currently passable to all vehicle types?”
2. “What passability status does SitRep #5 list for Junction Abbat-Guingin in Wasid, Nagtipunan, Quirino?”

For each question record:

- Your independent outcome: `answered`, `pending`, or `ambiguous`.
- Exact status/value in each relevant row and the printed row timestamp, including timezone conversion.
- Exact report title/as-of time, `artifact_id`, catalog `version_id`, printed page, PDF page, and row locator.
- If answerable, your expected answer and which exact citation tuple(s) support it.
- If pending, why no eligible current evidence supports an answer at the horizon.
- Any conflict or ambiguity and your confidence.

### B. Mirasol–Nando–Opong Natablaan

Evaluation horizon for both questions: 29 Sep 2025 06:00 PHT. Verify the report header times and the K0344+990 row in the reports listed above.

1. “What reopening time was reported for K0344+990 in Natablaan?”
2. “Is K0344+990 in Natablaan currently passable at the SitRep #29 horizon?”

For each question record the independent outcome, exact row value and timestamp, report/version/row citation tuple(s), and reasoning. For the current-status question calculate observation age at the horizon explicitly. Determine whether the later report provides a new observation time or repeats the earlier one.

### C. Kristine–Leon

Evaluation horizon: SitRep #35 stated as-of time. Verify the report header; keep it distinct from the archive filename date.

1. “What reopening time was reported for Rizal–Sto. Tomas Overflow Bridge?”
2. “Was Rizal–Sto. Tomas Overflow Bridge passable at SitRep #35's stated as-of time?”

For each question record the independent outcome, exact row value and timestamps, report/version/row citation tuple(s), and reasoning. For current passability calculate the age from the row-level passable time to the #35 report horizon. Confirm whether #35 reports a new status observation or repeats the observation in #29.

## Overall review and adjudication

- Did each artifact ID/version ID map to the report title and report-as-of time shown in the PDF? ____________________
- Did every cited page and row locator identify the named segment? ____________________
- Did the row timestamps and timezone conversions match the evidence? ____________________
- Were any conflicting values, repeated rows, or omitted context found? ____________________
- Did each expected deferral follow from missing, conflicting, or stale evidence under the frozen rule? ____________________
- Recommendation: `agree`, `disagree`, or `needs adjudication` ____________________
- Reviewer notes / confidence: __________________________________________________

Do not open the annotation or policy-run files until this completed packet has been returned. Afterward, disagreements must be logged and adjudicated before annotation versions are updated or any cross-case scores are pooled.
