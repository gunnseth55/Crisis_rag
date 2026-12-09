# Policy baseline sweep v1: findings

The cap grid was declared in `policy_baseline_sweep_v1.json` before the sweep. All five policies received the same questions, catalog, source payloads, timestamps, and an empty evidence store within each case/cap. Every policy-cap run used a new store. Full traces and raw outcomes are in `runs/policy-baselines-v1/policy_baseline_sweep.json`.

Historical numbers below are descriptive answer-with-citation counts only. Ramil, Natablaan, and Kristine–Leon remain gated on a blind human review before their labels or outcomes can be pooled. Synthetic fixtures are scored only against their constructed labels.

## Evidence awareness versus smallest PDF

| Case / cap | Smallest affordable | Adaptive sequential | Outcome |
|---|---|---|---|
| Synthetic evidence-over-freshness, 1,275 B | `newer-decoy`; 0 recoveries; 1,265 B | `older-evidence`; 1 recovery; 1,268 B | Evidence coverage beats a slightly cheaper irrelevant download at one-transfer cap. Frozen evidence ranking also recovers from `older-evidence`. |
| Synthetic evidence-over-freshness, 1,870 B | Decoy then evidence; 1 recovery; 1,853 B | Evidence only; 1 recovery; 1,268 B | Same recovery, 585 B lower with evidence-aware selection. Both PDFs are the same size, so this difference is not file-size selection. |
| Ramil, 1,100,000 B | SitRep #3; 0 answers recovered | SitRep #5; 1 answer recovered | SitRep #3 is smaller but lacks the Junction Abbat-Guingin row; #5 has it. Freshness-first and frozen evidence ranking also choose #5. This is a promising real evidence-coverage result, but remains provisional until the blind human review. |
| Natablaan, 3,500,000 B | SitRep #17; 1 answer recovered | SitRep #17; 1 answer recovered | Freshness-first chooses the larger #29. The smaller-file baseline exactly matches adaptive's transfer and answer in this repeated-row window. |
| Kristine–Leon, 9,555,000 B | SitRep #29; 1 answer recovered | SitRep #29; 1 answer recovered | Freshness-first chooses larger #35. Both reports contain the same reopening observation; selecting the smaller PDF explains the lower bytes without an evidence-coverage advantage. Human review remains pending. |

This comparison shows why the Natablaan byte reduction alone cannot establish evidence awareness: smallest-PDF-first reproduces its choice. Ramil points to a different possibility because size-first spends the cap on #3 while adaptive selects #5, which carries the missing row. Keep that as a descriptive, not pooled, result until the human review is returned.

## Reassessment and reranking versus a frozen ranking

| Synthetic replan cap | Adaptive sequential | Frozen evidence ranking | Outcome |
|---:|---|---|---|
| 1,780 B | `report-a-multi`; 1 recovery; `q-sector-pair` pending | Same first transfer; 1 recovery; `q-sector-pair` pending | Only one report fits; no second-choice effect is possible. |
| 2,370 B | `report-a-multi` then `report-c-final`; 2 recoveries; 2,359 B | `report-a-multi` then `report-b-newer`; 1 recovery; `q-sector-pair` pending; 2,367 B | After verifying A, adaptive reranks for the still-missing Sector D evidence. Frozen ranking follows its initial order and spends the second transfer on B. |
| 2,960 B | A then C; 2 recoveries; 2,359 B | A, B, then C; 2 recoveries; 2,959 B | Both eventually recover the answers, while reranking avoids one redundant 512-byte report and saves 600 application-layer bytes. |

The 2,370-byte case is the clearest controlled evidence that reassessment and reranking can change recovery under a fixed cap. The 2,960-byte case shows its byte-cost effect when the cap permits the frozen policy to continue.

## Cap controls and repeated-observation cases

- In the synthetic evidence case, raising the cap from 1,275 B to 1,870 B lets smallest-first recover only after its decoy transfer; adaptive recovers with one report.
- In Ramil, 800,000 B permits only #3 and produces no Junction answer for any policy. At 1,100,000 B, smallest-first still chooses #3, while adaptive, frozen ranking, freshness-first, and singles-and-pairs choose #5. These are currently unreviewed historical labels.
- In Natablaan, 2,400,000 B permits only #17; 3,500,000 B permits either report but only one transfer; 5,800,000 B permits both repeated reports. The current-status question stays deferred even after both transfers.
- In Kristine–Leon, 9,368,000 B fits the catalog but no PDF; 9,370,000 B permits #29; 9,555,000 B permits either one; 18,930,000 B permits both. Current passability stays pending after either or both repeated old rows.

## Claim limits

Do not pool the historical results until the second human reviewer completes `blind_human_review_packet_v1.md` and any disagreements are adjudicated. The Ramil smallest-first contrast is the most promising historical evidence-awareness result in this sweep, but its gold labels have not passed that human gate. Natablaan and Kristine–Leon demonstrate that lower byte use can come from choosing smaller reports that repeat the same fact. Synthetic replan is the controlled demonstration of reranking value.
