# Claim and interpretation criteria

This document sets the prospective rules for interpreting the historical and synthetic decision-sync comparisons. It is not a result and does not change the frozen Ramil pilot protocol.

## Primary comparison: adaptive sequential vs. freshness-first

- The main empirical question is whether adaptive sequential selection increases **grounded recoveries** over freshness-first selection under identical reviewed questions, candidate catalogs, byte caps, evaluation times, and evidence rules.
- Count a recovery only when the final status, answer value, and required citation meet the evaluator annotations. A status-only match is not a grounded recovery.
- A positive result on independently reviewed historical cases is the primary evidence for the adaptive-selection claim. A tie with joint selection does not weaken that result.
- Report per-case counts, transfer choices, byte use, and deferrals alongside any aggregate. Do not report a percentage without its numerator and denominator.

## Joint-selection claim

- A joint-selection advantage requires a reviewed historical case in which two or more artifacts provide complementary required facts, the byte cap forces meaningful competition, and joint selection produces more grounded recoveries than adaptive sequential selection.
- If complementary evidence occurs only in synthetic fixtures, describe joint selection as a controlled experiment or proof of concept. Do not claim a demonstrated historical benefit.
- If joint and adaptive selection tie on a historical complementary-evidence opportunity, report the tie. Do not claim that either method is generally equivalent from a small sample.

## Interpreting historical ties

- First classify whether a case provided a **real selection opportunity**: at least two feasible transfer choices existed, and choosing differently could change a reviewed answer or citation under the shared cap.
- If policies tie because they selected the same useful report, or because no available report could settle the question, classify the case as no demonstrated opportunity for comparative gain. Report the tie and any correct deferral; do not count a forced guess as recovery.
- If policies choose different reports under a real opportunity but still tie in grounded recoveries, report that no gain was measured in that case. Across multiple such reviewed opportunities, a consistent tie supports framing the contribution around reproducible deferral, evidence-based reassessment, and the conditions under which smarter selection has room to help.
- If adaptive sequential beats freshness-first on reviewed historical cases while joint selection ties adaptive, make adaptive selection the main result and joint selection the controlled experiment.

## Evidence tiers and limits

- **Historical, independently reviewed:** may support empirical claims within the sampled incidents and frozen protocol.
- **Synthetic controlled fixtures:** demonstrate that specified selection and reassessment behaviors execute as designed; they do not count as historical evidence or contribute to historical performance totals.
- **Unreviewed annotations or unavailable reports:** feasibility leads only. Do not use them to support performance claims.

If the historical set has no real selection opportunities, the correct conclusion is that this set cannot establish whether adaptive selection improves recovery. That is different from evidence that adaptive selection does not help.
