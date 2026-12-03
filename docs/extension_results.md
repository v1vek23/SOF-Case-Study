# JKP micro-cap and large-cap results

The historical micro-cap portfolios had higher mean cohort Sharpe in both estimation horizons and in every prespecified subperiod. The difference remained positive when both segments were held to five PCs. The size-CMP inputs share the same within-size rank-weighting rule. They are distinct from Table 2's capped value-weighted tercile factors. This is a descriptive extension of the frozen portfolio method using the [locked design](extension_spec.md).

## Paired cohort comparison

| IS/OOS | Candidates | Scored pairs | Micro mean Sharpe | Large mean Sharpe | Micro minus large | 95% interval, 36-month blocks | 95% interval, 60-month blocks |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 120/36 | 661 | 645 | 3.889 | 1.637 | **2.252** | [2.015, 2.621] | [1.982, 2.699] |
| 60/36 | 661 | 595 | 3.443 | 1.251 | **2.192** | [1.836, 2.739] | [1.846, 2.806] |

The paired moving-block intervals used 2,000 draws each and seed 4281769. The unit resampled is a block of consecutive formation months, with both segment outcomes and unscored positions kept together. Adjacent cohorts share 35 of 36 OOS months. The intervals describe historical sampling variability under the observed calendar and model, with no control for other size-correlated traits. Nonwrapping blocks represent edge dates less often than interior dates. These are percentile intervals with a limited number of effectively distinct long blocks.

### Dependence sensitivity

| Block design | 120/36 interval | 60/36 interval |
| --- | --- | --- |
| 36 months, nonwrapping | [2.015, 2.621] | [1.836, 2.739] |
| 60 months, nonwrapping | [1.982, 2.699] | [1.846, 2.806] |
| 120 months, nonwrapping | [1.983, 2.769] | [1.973, 2.813] |
| 120 months, circular | [1.846, 2.690] | [1.567, 2.725] |

All intervals use 2,000 draws and seed 4281769, keeping each pair and missing-pair position in its chronological block. The circular variant gives edge months equal chances of entering a block and joins the historical end to the start for resampling. The range of mean differences across all 36 OOS-only non-overlapping phases was **1.909–2.703** and **1.877–2.554**. Using strides of IS + OOS months for no shared months anywhere in the full cohort gives **1.220–3.230** at 120/36 (3–5 scored pairs per phase) and **1.398–3.041** at 60/36 (5–7). These phase ranges are descriptive and do not guarantee independence. Adjacent cohorts also share up to 119 IS months. Effective independent information is much smaller than the nominal pair counts. The bootstrap does not account for data construction or publication hindsight.

The checksum-pinned February 2022 archive reproduced 153 shared IDs, 136,237 matched observations and 73 negative original-study directions. IS eligibility used the intersection of complete, positive-variance histories. Joint counts ranged from 116 to 153 (mean 147.20, 15 changes) for 120/36, and from 133 to 153 (mean 149.47, 12 changes) for 60/36. There were no missing held factor returns. Micro scored all 661 candidates at each horizon. Large scored 645 and 595, with all exclusions due to zero PCs. The separate zero-Sharpe convention includes all 661 formations, producing differences of **2.253** and **2.195**. The zero denotes a convention for cash whose Sharpe is undefined.

| First OOS month | 120/36 pairs | 120/36 difference | 60/36 pairs | 60/36 difference |
| --- | ---: | ---: | ---: | ---: |
| 1963–1979 | 204 | 2.167 | 204 | 1.887 |
| 1980–1999 | 240 | 2.677 | 240 | 2.761 |
| 2000–2018 | 201 | 1.829 | 151 | 1.699 |

## Estimation stability

All means below cover the segment's own eligible or fitted formations, as appropriate. Exposure and cosine use aligned factor IDs and frozen cohort weights. Cohort exposure is rescaled to the calendar's 1% target IS monthly volatility.

| IS/OOS | Segment | Mean requested PCs | Mean retained PCs | Mean numerical rank | Rank-capped formations | Mean retained condition number | Mean cohort gross exposure | Adjacent weight cosine |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 120/36 | Micro | 60.34 | 60.34 | 118.98 | 0 | 3,204.9 | 14.16 | 0.909 |
| 120/36 | Large | 20.41 | 20.91 | 118.98 | 0 | 65.9 | 3.09 | 0.889 |
| 60/36 | Micro | 45.89 | 37.93 | 59.00 | 176 | 691.3 | 7.96 | 0.877 |
| 60/36 | Large | 12.82 | 14.25 | 59.00 | 0 | 52.9 | 2.74 | 0.818 |

The micro fit retained many more directions and had much larger condition numbers and gross factor exposures. Adjacent weight cosine did not show worse micro-cap alignment. The fixed-five comparison gave gaps of **1.675** and **1.780** across all 661 common fits. Holding the original paired dates fixed gives **1.693** and **1.846**, respectively. The 120/36 fixed-five gap was only **0.124** in 1963–1979, so the magnitude depends on portfolio dimension and era. The fixed-five sensitivity uses a constant dimension independent of the CAPM request and can therefore fit on dates where the primary large portfolio has zero PCs. Gross factor exposure is the sum of absolute factor-unit coefficients. It does not measure stock-level leverage after underlying holdings net.

### Realized versus targeted risk

These diagnostics use each segment's own scored cohorts for OOS/IS volatility and Sharpe, and fitted cohorts for conditioning. Unit IS variance in the fit makes the volatility ratio invariant to the subsequent 1% reporting scale.

| IS/OOS | Segment | OOS/IS vol, mean / median | Mean IS → OOS Sharpe | Condition number, mean / median / p90 | Monthly / annualized calendar vol |
| --- | --- | ---: | ---: | ---: | ---: |
| 120/36 | Micro | 2.007× / 1.506× | 9.259 → 3.850 | 3,205 / 292 / 10,626 | 2.50% / 8.65% |
| 120/36 | Large | 1.087× / 0.987× | 2.645 → 1.637 | 66 / 62 / 115 | 1.08% / 3.73% |
| 60/36 | Micro | 1.801× / 1.594× | 8.064 → 3.321 | 691 / 286 / 2,092 | 2.10% / 7.28% (idle cash) |
| 60/36 | Large | 1.038× / 0.936× | 2.432 → 1.251 | 53 / 27 / 115 | 0.90% / 3.12% (idle cash) |

The mean condition number is sensitive to extreme fits. For micro the Pearson correlations of realized/IS volatility with requested PCs, retained PCs and the retained condition number were **0.79, 0.79, 0.73** at 120/36 and **0.71, 0.71, 0.74** at 60/36. For large the correlations were **0.56, 0.56, 0.44** and **0.61, 0.61, 0.52**. These are descriptive associations over dependent cohorts. Greater realized risk and larger gross factor exposures limit risk-matched comparisons, and the IS-to-OOS Sharpe decline shows that training fit overstated historical subsequent performance.

### Independently verified five-PC sensitivity

| IS/OOS | Dates used | Pairs | Micro Sharpe | Large Sharpe | Difference |
| --- | --- | ---: | ---: | ---: | ---: |
| 120/36 | All scored fixed-five dates | 661 | 2.727 | 1.053 | 1.675 |
| 120/36 | Primary paired dates only | 645 | 2.764 | 1.071 | 1.693 |
| 60/36 | All scored fixed-five dates | 661 | 2.775 | 0.994 | 1.780 |
| 60/36 | Primary paired dates only | 595 | 2.893 | 1.047 | 1.846 |

All fixed-five fits requested and retained exactly five PCs. The CAPM screen count remains separately available. Median condition numbers range from 9.37 to 10.05, and mean gross exposures from 1.52 to 1.60. All-fit figures include dates where the primary CAPM screen selected zero large-cap PCs. The primary-date restriction holds the calendar population fixed when comparing dimensions. This sensitivity leaves the primary specification unchanged.

## Calendar path and hypothetical factor-reallocation charges

The calendar series averages simultaneously active **paired IS-valid** vintages scaled to 1% ex ante monthly volatility, separate from the mean cohort Sharpe. The January 1963 to November 1965 ramp and February 2018 to December 2020 wind-down have fewer possible active vintages than the interior; eligibility can further reduce coverage. The 120/36 path has 1–36 paired active vintages and covers all 696 months. The 60/36 path has 0–36 and is missing **October 2011–June 2013** (21 months) because no shared fitted vintage is active. Its primary full-calendar metrics are undefined. The 60/36 figures below expressly assume zero gross return while idle, charging entry and exit exposure changes as usual. No path shown had a nonpositive monthly wealth multiplier. The final close-out proxy is separate.

| Calendar path | Segment | Gross annual mean | Gross annual vol | Gross Sharpe | Gross max drawdown | Mean gross exposure | Mean monthly turnover |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 120/36 | Micro | 25.99% | 8.65% | 3.006 | −6.21% | 10.68 | 0.466 |
| 120/36 | Large | 6.06% | 3.73% | 1.627 | −9.98% | 2.60 | 0.101 |
| 60/36, idle cash | Micro | 20.88% | 7.28% | 2.867 | −8.74% | 5.61 | 0.334 |
| 60/36, idle cash | Large | 4.26% | 3.12% | 1.364 | −12.63% | 2.00 | 0.115 |

Cells show annualized arithmetic return / calendar Sharpe. Charges are one-way basis points per unit of changed aggregate factor exposure.

| Charge | 120/36 micro | 120/36 large | 60/36 micro, idle cash | 60/36 large, idle cash |
| --- | ---: | ---: | ---: | ---: |
| 0 bp | 25.99% / 3.006 | 6.06% / 1.627 | 20.88% / 2.867 | 4.26% / 1.364 |
| 10 bp | 25.43% / 2.972 | 5.94% / 1.595 | 20.48% / 2.822 | 4.12% / 1.319 |
| 25 bp | 24.59% / 2.918 | 5.76% / 1.546 | 19.88% / 2.751 | 3.92% / 1.252 |
| 50 bp | 23.19% / 2.820 | 5.46% / 1.463 | 18.87% / 2.627 | 3.57% / 1.138 |

At 50 bp the annual mean penalty was 2.80 percentage points for 120/36 micro versus 0.60 for large. For 60/36 with idle cash, it was 2.01 versus 0.69. The machine-readable break-even fields solve the narrow linear factor-reallocation equation for zero arithmetic return. They are mathematical extrapolations outside the scenario grid and omit close-out. They give no estimate of viable historical trading costs. At 50 bp the separate close-out charges were 2.33% / 1.05% and 2.29% / 1.34% of the modeled dollar base, respectively.

## Limitations

Under the selected historical JKP CMP construction, micro-cap portfolios showed substantially greater **gross** risk-adjusted performance. The gap was smaller in the recent subperiod, and 60/36 lost more paired formations and had a 21-month calendar gap. Fixed dimension lowers the gap while retaining a positive average. Training-volatility normalization leaves substantially different realized risks across the groups.

JKP's retrospective available-next-month-return screen may select different stocks in micro-cap than in large-cap. The list of 153 characteristics and signs uses published research that was unavailable at many early formation dates. Both are potential size-asymmetric selection risks that could overstate the micro advantage. Their size and even their net effect cannot be measured with this archive. The extension compares common within-size rank-weighted CMP construction across two NYSE size bands, while Table 2 uses capped value-weighted tercile HML. Size covaries with liquidity, industry and other characteristics. The comparison is descriptive and cannot identify a causal capitalization effect.

The hypothetical factor-reallocation charge measures changes in aggregate factor coefficients. It omits stock trades within each factor, spreads, market impact, borrow fees, short availability, financing, execution prices and capacity. These omissions matter especially for micro-cap stocks. The return and Sharpe scenarios cannot establish trading-cost robustness, scalable portfolios, or executable net alpha. The archive does not establish real-time implementability.

The [machine-readable tables](../outputs/tables/extension-audit-fixes/results.json) include every cost scenario, monthly active counts and exposure/turnover summaries, and the [figures](../outputs/figures/microcap-extension/) are reproducible from those results. See the [README](../README.md#run-the-project) for the run commands.

### Validation

All 33 tests passed. The independent verifier rebuilt primary and fixed-five Sharpe from saved returns, both fixed-five date populations, the calendar path and turnover from aligned factor weights, all charge scenarios, and the block and phase sensitivities. The primary replay checks fitted weights, exposures, returns and Sharpe against the original cohort files. The frozen Table 2 replay checks all 28 summary rows.
