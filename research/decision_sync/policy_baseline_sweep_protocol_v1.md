# Policy baseline and reranking sweep v1

**Predeclared:** 10 Dec 2026, before running this sweep. Machine-readable plan: `policy_baseline_sweep_v1.json`.

## Comparisons

Run five policies on each case and cap:

1. **Freshness first:** existing newest-affordable baseline.
2. **Smallest affordable:** choose the affordable artifact with the smallest PDF size without using coverage information; break size ties by artifact ID, then reassess. Request bytes are still counted in total use. This measures whether transfer savings are explained by file size alone.
3. **Adaptive sequential:** existing evidence-per-byte selection, reassessed and reranked after each verified transfer.
4. **Frozen evidence ranking:** apply the adaptive sequential evidence-per-byte ranking once, before the first transfer, then follow that fixed ranking among still-affordable candidates. Still reassess answers after every transfer, but do not change the remaining rank order. This measures the added value of reassessment-driven reranking.
5. **Singles and pairs:** existing joint-selection comparison.

The primary controlled contrasts are `adaptive_sequential` versus `smallest_affordable` and `adaptive_sequential` versus `frozen_evidence_ranking`. Keep freshness-first and singles-and-pairs as context. Request-byte overhead is charged using each policy's actual policy name, so exact transfer totals can differ by a few bytes.

## Shared run conditions

For every case, all policies and caps use the same saved questions, catalog, report payloads, availability timestamps, observation timestamps, and an initially empty evidence store. A new store is created for every policy/cap pair. Each cap is shared by all five policies within that run. The cap grid is fixed in the JSON plan; do not move thresholds after observing choices.

The caps span no transfer, one affordable transfer, multiple individually affordable reports competing for one cap, and budgets that permit sequential transfers. They are **case-specific byte values**, selected around the artifact sizes; do not compare raw bytes across unrelated cases as a common budget.

## Cases and limits

- Synthetic evidence-over-freshness isolates evidence awareness from file size; both reports are the same size.
- Synthetic replan-after-verification isolates whether a first verified report should change the next choice.
- Ramil compares SitRep #3 and #5 at 1.1 MB: both fit separately, but only the newer #5 contains Junction Abbat-Guingin evidence. This is a source-grounded evidence-coverage check, but not an older-resolver/newer-decoy test; freshness-first can choose the same resolver.
- Natablaan and Kristine–Leon contain repeated evidence and help measure size-based transfer differences and stale-status deferral. Historical label scores remain provisional until the blind human review packet is completed.

## Reporting

Save each cap's per-policy transfers, total bytes, final answer/status/citation, pending set, and selection trace, including the frozen ranking. Synthetic labels may be scored within their own fixture. Keep each historical case separate and descriptive while human review is pending. Do not pool scores across cases or present a historical adaptive recovery advantage without reviewed labels and a case where the policies choose different evidence with different answer outcomes.
