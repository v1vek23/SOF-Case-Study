# Table 2 reconstruction after the independent audit

The reconstruction uses rank-capped, mean-preserving correlation PCA and 36-month holdouts. Missing held-factor returns contribute zero at frozen weights. Zero-PC cohorts count toward requested-PC averages and are excluded from the primary Sharpe average. The [original summary](table2_original_summary.json) and [verification findings](verification_findings.md) document the comparison.

## Main comparison

Published values are from Table 2, printed p. 30. Requested counts and percentages use all formations with an eligible universe and a valid screen. The percentage averages N_t divided by the number of eligible factors in each formation, multiplied by 100. Retained statistics use the scored revised cohorts, which in this run are also the fitted revised cohorts.

| Database | IS/OOS | Published Sharpe | Original Sharpe | Revised Sharpe | Published PCs / % | Revised requested PCs / % | Revised retained PCs / % |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| JKP | 120/36 | 1.86 | 1.816 | 1.816 | 22.2 / 18.4% | 22.35 / 18.62% | 22.51 / 18.76% |
| JKP | 60/36 | 1.24 | 1.372 | 1.374 | 13.5 / 10.7% | 13.57 / 10.73% | 14.45 / 11.43% |
| CZ | 120/36 | 3.99 | 4.630 | 4.008 | 40.4 / 28.5% | 40.53 / 28.98% | 40.53 / 28.98% |
| CZ | 60/36 | 2.78 | 3.148 | 2.949 | 25.9 / 17.0% | 26.01 / 17.27% | 23.90 / 16.15% |

| Database | IS/OOS | Candidate / count-eligible | Original scored | Revised scored | Missing-OOS fitted cohorts, original → cap | Zero PC | Rank limited |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| JKP | 120/36 | 979 / 979 | 972 | 972 | 0 → 0 | 7 | 0 |
| JKP | 60/36 | 1,039 / 1,039 | 968 | 974 | 0 → 0 | 65 | 6 |
| CZ | 120/36 | 979 / 979 | 640 | 979 | 339 → 339 | 0 | 0 |
| CZ | 60/36 | 1,039 / 1,039 | 474 | 1,039 | 440 → 488 | 0 | 125 |

## OOS and rank sensitivities

Cells show Sharpe (scored formations). Scoring requires finite positive sample SD. The complete-block and zero-contribution policies use 36 monthly values. The partial policy uses only months with every held return observed, with at least two such months.

| Database | IS/OOS | Rank choice | Complete blocks | Zero contributions | Partial observed windows |
| --- | --- | --- | ---: | ---: | ---: |
| JKP | 120/36 | Exclude or cap | 1.816 (972) | 1.816 (972) | 1.816 (972) |
| JKP | 60/36 | Exclude | 1.372 (968) | 1.372 (968) | 1.372 (968) |
| JKP | 60/36 | Cap | 1.374 (974) | 1.374 (974) | 1.374 (974) |
| CZ | 120/36 | Exclude or cap | 4.630 (640) | 4.008 (979) | 4.249 (966) |
| CZ | 60/36 | Exclude | 3.148 (474) | 2.647 (914) | 2.907 (901) |
| CZ | 60/36 | Cap | 3.440 (551) | 2.949 (1,039) | 3.183 (1,026) |

For CZ 120/36, removing the complete-block filter with frozen weights reduces the mean by 0.623. For CZ 60/36, switching to zero contributions under the original rank rule reduces the mean by 0.501, then capping rank raises it by 0.302. Rank capping in a complete-block-only analysis raises the CZ 60/36 mean by 0.292 and restores 77 scored formations. These are within-run policy comparisons. They do not identify the unavailable returns or the authors' method.

Zero contributions keep fixed positions and set only missing return terms to zero. The assumption is neither an observed zero return nor an execution or liquidation model. Partial windows discard entire affected portfolio months and estimate a different horizon. Under rank capping, 326 CZ 120/36 and 475 CZ 60/36 scored partial windows had fewer than 36 observations, with as few as two. Each CZ partial-window variant leaves 13 affected fitted cohorts without a score.

The cash-summary sensitivity adds a zero to the Sharpe average for each zero-PC formation only. A zero-volatility cash position has undefined Sharpe; zero here is a reporting convention. The revised JKP averages become **1.803** (979 summary observations) and **1.288** (1,039). CZ has no zero-PC cohorts. The literal R·V projection with full covariance under cap and zero contributions gives JKP **1.857 / 1.403** and CZ **3.987 / 2.822** at 120/36 and 60/36. The primary projection stays R·D⁻¹·V.

## Cohort exclusions across time

Cells show original → revised scored counts out of all candidates in the formation decade. The machine-readable decade table gives inclusion and exclusion percentages for each variant. The 2010s stop in December 2017 because each formation requires a subsequent 36-month calendar.

| Formation decade | JKP 120/36 | JKP 60/36 | CZ 120/36 | CZ 60/36 |
| --- | ---: | ---: | ---: | ---: |
| 1930s | 40→40/43 | 80→80/103 | 6→43/43 | 25→103/103 |
| 1940s | 120→120/120 | 120→120/120 | 68→120/120 | 68→120/120 |
| 1950s | 120→120/120 | 120→120/120 | 101→120/120 | 70→120/120 |
| 1960s | 120→120/120 | 117→117/120 | 89→120/120 | 88→120/120 |
| 1970s | 120→120/120 | 120→120/120 | 120→120/120 | 84→120/120 |
| 1980s | 120→120/120 | 114→120/120 | 120→120/120 | 55→120/120 |
| 1990s | 120→120/120 | 120→120/120 | 105→120/120 | 53→120/120 |
| 2000s | 120→120/120 | 111→111/120 | 0→120/120 | 0→120/120 |
| 2010s | 92→92/96 | 66→66/96 | 31→96/96 | 31→96/96 |

Both original CZ horizons exclude the entire 2000s and every formation from February 2014 through December 2017. At 120/36, the longest contiguous absence is **October 1998 through June 2011**. This corrects the audit narrative's February 1998 start. At 60/36, the original rules jointly remove **August 1984 through April 1991** and **October 1995 through June 2011**. The diagnostics list every uninterrupted exclusion span.

Using JKP scores on the same dates, the mean is **2.135 versus 1.212** on dates where CZ 120/36 was scored versus excluded (636 versus 336 JKP scores). At 60/36 it is **1.713 versus 1.076** (450 versus 518), treating both missing-OOS and rank failures as CZ exclusions. This establishes a selection difference in timing and benchmark performance. It does not estimate what an unavailable CZ portfolio would have earned.

## Limits of the reconstruction

Rank capping applies only to identified nonzero-variance PCs. Centering limits 60-month rank to 59. The run records the covariance cutoff implied by the existing SVD tolerance and does not add a tuned floor. The paper leaves rank, zero-PC treatment, missing returns, the precise CAPM benchmark and standard errors, score scaling, cohort boundaries, and summary denominators open. The closer requested-PC counts support reporting them separately; proximity alone does not establish the paper's implementation. The March 2022 CZ archive extends through 2021 and has one unknown weighting label, whereas Table 1 reports coverage through 2020 and 27 value-weighted factors. Truncating dates cannot restore the paper’s exact vintage.

Rank capping keeps the fit in the identifiable subspace. Zero contributions preserve the intended calendar without conditioning the scored CZ population on future availability. This is a reconstruction on the documented data vintages. Missing contributions are an assumption about unobserved returns.

## Reproduction and verification

Run the [README commands](../README.md#run-the-project). The saved records contain IS dates and factor counts, signed CAPM statistics, requested and retained dimensions, eigenvalue thresholds and loadings, weights, OOS dates, missing factors, policy returns and exclusions. Full cohort files are in the ignored local directory `data/table2-audit-fixes/`. The [committed aggregates and test logs](../outputs/tables/table2-audit-fixes/) include all 28 variants, decade rates, and the original-convention replay. At the time of the Table 2 audit, all 22 tests passed, including the original 17. The current full suite has 33 tests and runs through GitHub Actions.
