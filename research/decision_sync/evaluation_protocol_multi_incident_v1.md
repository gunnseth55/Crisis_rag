# Multi-incident historical evaluation protocol v1

**Status:** frozen protocol draft for source-reviewed cases. Gold annotations are not independently reviewed yet; policy outputs are not the final evaluation until that review is complete.

## Scope and comparison

Compare freshness-first, adaptive sequential, and singles-and-pairs on the same initial evidence, pending questions, reconnect horizon, report catalog, availability cutoff, and byte cap **within each case**. A case may have a different cap from another case to fit its report sizes; do not compare raw bytes across cases as if the budgets were equal. Start with an empty downloaded-evidence store for the fixtures listed in the table. The initial answer is deferred for each listed question unless its fixture explicitly says otherwise.

The supplemental baseline sweep adds `smallest_affordable` and `frozen_evidence_ranking` to isolate file-size selection and adaptive reranking. Its predeclared caps and exact definitions are in `policy_baseline_sweep_protocol_v1.md`; those comparisons do not change this protocol's historical question labels or review gate.

The primary outcome is the number of correctly cited answers recovered from the initially pending cohort. Also report, per case and policy: total bytes used, incorrect answers issued, expected deferrals preserved, files transferred, and each question's final answer/status/citation. Provide aggregate counts with denominators; do not hide ties in averages.

## Frozen time and transfer rules

- A complete PDF is the transfer unit. Every policy in a case gets the same catalog and the same application-byte cap.
- Report as-of time is the availability proxy: a report is eligible only if its stated as-of time is no later than reconnect time. Actual public posting time is unverified, so results must not claim real-world release latency.
- Use the row-level observation timestamp to judge the fact's age. A later report repeating an old observation does not refresh it.
- For road passability questions, an observation is current only when it is between the reconnect horizon and 86,400 seconds before it, inclusive. This is an evaluation convention, not a road-safety standard.
- Historical-event questions, such as “what reopening time was reported?”, are scored as historical facts and are not subject to the 24-hour current-status window.
- Conflicting evidence at the same time, missing evidence, and stale evidence remain pending unless the frozen question annotation explicitly defines another outcome. Never infer a status from a report date alone.
- The exact catalog, caps, reconnect time, and starting artifact set are fixed in the reviewed evaluation table and replay configs. Do not tune them after seeing policy results.

## Annotation and citation scoring

Before running the comparison, freeze each question's wording, expected status/value or expected deferral, acceptable exact artifact/version/row citations, and source locators. Keep these labels out of policy inputs. A recovery counts only when the answer is correct, its citation matches an allowed artifact/version/row, and its final state is answered. A deferral counts as preserved only when the expected state is pending and the policy leaves it pending. Wrong or unsupported answers count as incorrect even if they sound plausible.

Two reviewers should check source rows and labels. The second reviewer must be a human and must work from the PDFs and the blind human packet without seeing current gold labels, the historical evaluation table, AI review records, or policy runs. A separate AI source check is useful provenance but does not substitute for the human review. Record disagreements and adjudication in a new annotation version; do not overwrite labels silently. Do not pool cross-case scores until every case in the pool has completed human review and adjudication. If a frozen rule changes, bump the protocol version and rerun every case.

## Claim limits

Natablaan currently demonstrates saving a deferred question, selecting a report under a byte cap, and revising the original answer with a citation. Its shared-window saved replay recovered the same historical reopening answer under all three policies; adaptive sequential used fewer bytes than freshness-first in the dashboard run. This is an implementation/reassessment demonstration, not a policy recovery advantage.

Ramil's initial replay is a one-incident feasibility pilot: all policies selected SitRep #5 and achieved one grounded recovery while preserving the expected deferral. Kristine–Leon is a repeated-observation candidate and is expected to tie if either report is selected. Neither establishes a general policy advantage. Keep joint selection as a controlled comparison unless a reviewed real case contains distinct complementary facts that compete under the same cap. Synthetic complementary cases must be labeled synthetic.

Do not claim model/training improvement, general retrieval accuracy, or operational safety from these hand-normalized historical replays.
