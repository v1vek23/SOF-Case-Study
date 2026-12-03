# Independent verification findings

The Table 2 and size-extension reviews were performed separately with Claude Code on saved outputs. They checked the arithmetic and timing independently of the production summaries. The historical Table 2 review is preserved in Git. The findings below distinguish verified discrepancies from choices the paper leaves open. The original Table 2 review is retained in the private development archive. The findings and corrections relevant to this version are summarized below.

## Table 2

The review reproduced the original rolling summaries from 4,036 formation records. It checked exact date alignment, IS-only eligibility and fitting, conventional OLS t-statistics, eigenvalue order and orthogonality, mean-preserving projections, tangency weights and block Sharpes. The data preparation code was reviewed without re-downloading the raw inputs. The main discrepancies were in the evaluation sample and summary denominators.

| Finding | Treatment in the reconstruction |
| --- | --- |
| F1. The complete-block rule removed long stretches of the CZ history. JKP Sharpes were lower on the dates that CZ excluded. | The primary run keeps 36 months and assigns zero to missing return contributions at frozen weights. Complete-block and partial-window scores remain available with decade coverage and matched-date diagnostics. |
| F2. Excluding requests above rank removed 125 CZ and six JKP 60-month formations. The centered matrices had rank 59. | The primary run caps the retained count at rank and records the cutoff. Rank exclusion remains a comparison. |
| F3. Scored-cohort PC averages condition on later OOS availability. | The reported requested count and share use all eligible screened formations. Retained counts and Sharpe averages use their own documented denominators. |

The original review also raised the zero-PC convention, raw versus excess market returns, the exact source vintage, signed versus absolute t-statistics, the covariance projection, and the SD divisor. The reconstruction reports cash-as-zero and raw-projection comparisons. Strict-cutoff, absolute-t, and alternate-benchmark checks are count diagnostics. The project does not refit with absolute t-statistics, a different annualization convention, a tuned rank floor, or an alternate CZ vintage. The paper does not resolve its own rank, missing-return, or denominator rules. The [Table 2 results](table2_results.md) contain the original replay and observed effects.

## Size extension

The independent review reproduced the headline Sharpes, original bootstrap intervals, weights, calendar returns, and factor turnover. It found no arithmetic or timing defect affecting the headline results.

| Finding | Treatment in the final results |
| --- | --- |
| E1. The rank flag compared rank with the CAPM count in fixed-five mode. | The flag compares rank with the actual requested dimension. None of the fixed-five fits hits the rank cap. |
| E2. Fixed-five reporting used the CAPM count as the requested dimension. | Requested PCs, CAPM significant-factor count, and retained PCs are now separate fields. Complete fixed-five records support independent verification on both date populations. |
| E3. Extreme condition numbers pulled up the mean. | Conditioning is reported with mean, median, and 90th percentile. The results also show realized-to-training volatility and its association with dimension and conditioning. |
| Dependence and coverage. Adjacent formation windows share training and OOS months. Recent large-cap zero-PC exclusions contribute to the 21-month calendar gap. | The paired 36- and 60-month bootstrap remains in place. The analysis also reports 120-month nonwrapping and circular blocks and phase summaries with disjoint evaluation or full cohort windows. The shorter calendar uses idle cash only as a sensitivity. |
| Cost interpretation. Changes in factor exposures omit trading inside each factor. | The figure shows calendar Sharpe under hypothetical factor-reallocation charges. Mathematical break-even rates appear only in the machine-readable outputs. |
| Verification. Calendar and cost arithmetic need a check against cohort exposures rather than only saved calendar rows. | The verifier rebuilds cohort Sharpes, both fixed-five date populations, calendar returns, aligned exposures, turnover, charges, and uncertainty from saved records. |

Remaining limits include next-return screening, publication hindsight in factor selection and directions, unequal realized risk, CMP versus HML construction, stock-level microstructure, shorting, and capacity. The archive does not identify the size or direction of all such effects. The [extension results](extension_results.md) record these limitations and the updated estimates.
