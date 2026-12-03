# Table 2 data manifest

Downloaded and inspected December 2, 2026. These are reconstruction vintages. The assigned paper identifies the preferred constructions and 1926–2020 span (pp. 4, 6 n. 4, 29–30). It does not pin files or checksums. The downloader pins the exact files below and verifies cached copies. For the repackaged Dropbox ZIP it pins the three data-member hashes.

## Downloaded inputs

| Local raw filename | Identity and source | Observed SHA-256 |
| --- | --- | --- |
| `PredictorLSretWide.csv` | CZ March 2022, original-paper monthly long–short returns, wide. [Publisher file](https://drive.google.com/file/d/1ufpH-jAQL1OjqKblnsyU5-ozz_BVk99m/view) | `5d4d5bf71b4856ceb979e88014f07b3964cf95244c73bd96539f2fa05f5c0fd2` |
| `PredictorPortsFull.csv` | CZ March 2022, long portfolio data with `port=LS` as the long–short cross-check. [Publisher file](https://drive.google.com/file/d/1ukIv9tQ1yJLNSvI9blmiq0bJlPjHj5C3/view) | `9a61c69bcd16e8745b305e7f40edc615674012b4289bcb5bb0fe1621f41691ca` |
| `SignalDoc.csv` | CZ revision `2022.03`. [Metadata](https://huggingface.co/datasets/OpenSourceAP/CrossSection/resolve/2022.03/SignalDoc.csv?download=true) | `2cd2e6720b4956e7be2391b47fc5cffd80e68d2829aa3be86a3aa007ed6f1697` |
| `JKP-replication.zip` | Authors' publication replication archive, members dated February 10, 2022. Primary members are `Data/hml.csv` and `Factor Details.xlsx`. `Data/market_returns.csv` is pinned for provenance as a benchmark alternative. [Authors' archive](https://www.dropbox.com/sh/wcrjok1qyxtrasi/AABZ90GDCUvIzDzijt8Qoo3ha?dl=1) | `74e8b39430a3decdbdd7a13873f3b92c2d47fbfa03c8b8e7a590103375f39ef7` (observed repackaged ZIP) |
| `F-F_Research_Data_Factors_CSV.zip` | U.S. Fama–French research factors, July 2022 cut, member `Historical_Archives/08 2022 Update/ftp/F-F_Research_Data_Factors.CSV`. The header identifies CRSP 202207 and Ibbotson T-bills. [French archive](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_factors_archive.html) | `846a6d2330504803faf710c608ca17ea0d71abb51a3859595f7fa95d2874dfb0` |

The current JKP `[usa]_[all_factors]_[monthly]_[vw_cap].zip` was also downloaded for comparison. Its CSV member is dated April 2026 and has a separate `direction` column. It is excluded from the reproducible path in favor of the closer archive. [Current portal](https://jkpfactors.com/data) · [JKP replication code and archive links](https://github.com/bkelly-lab/ReplicationCrisis) · [JKP release changes](https://github.com/bkelly-lab/jkp-data/blob/main/CHANGELOG_DATA.md)

## Observed coverage and missingness

Spans are across all series with observations. Individual series have different start and end dates. An interior gap counts only missing months between a series' first and last valid returns. Missing cells on the common span also count periods before a series starts or after it ends.

| Panel | Valid source span | Series | Valid source observations | Valid through 2020-12 | Interior gaps through 2020-12 | Missing cells through 2020-12 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| CZ March 2022 | 1926-01–2021-12 | 207 | 163,031 | 160,749 | 380 | 75,231 |
| JKP archive, USA after source screens | 1926-01–2020-12 | 153 | 137,242 | 137,242 | 18 | 37,178 |
| French monthly Mkt−RF and RF | 1926-07–2022-07 | 2 | 2,306 | 2,268 | 0 | 0 |

CZ has 75,433 blank source cells across the full release. JKP has 32 delivered U.S. roster rows with fewer than five stocks in one leg. Those returns are kept missing after screening. The other missing JKP factor-months lack delivered rows. The French monthly section has 1,153 complete months (1,134 through December 2020). The generated `data/prepared/coverage.json` enumerates the factor IDs, signs and weights, as well as each series' first and last finite observations, observation count, and interior gaps. The prepared CSVs preserve explicit blanks and leave absent keys absent.

## Data definitions and checks

- **CZ.** The wide headers match the 207 predictor acronyms in SignalDoc; the 163,031 nonmissing logged returns reconcile with `port=LS` in the long file. The wide and long returns are in percentage points and the pipeline divides them by 100 once. CZ aligns the long and short legs with the original study and already applies the published sign. The metadata reports 111 positive and 96 negative direction multipliers. We observed 180 EW, 26 VW, and an unspecified weighting for `DivYieldST`. Table 1 reports 180 EW and 27 VW. Keep the delivered factor with its label unresolved. The March 2022 release also revises some older series and extends the sample a year beyond the paper, so clipping December 2020 cannot establish vintage equivalence. [Release](https://www.openassetpricing.com/march-2022-data-release/) · [Portfolio date and sign convention](https://www.openassetpricing.com/faq/) · [Schema and units](https://huggingface.co/datasets/OpenSourceAP/CrossSection)
- **JKP.** Select `excntry=USA` and the 153 workbook `abr_jkp` identifiers. Select `ret_vw_cap`, the decimal USD high-minus-low tercile spread, then multiply by workbook `direction` exactly once (80 positive and 73 negative multipliers). For example, `at_gr1` uses −1, so the oriented factor buys low asset growth. The archive analysis uses three groups and caps stock weights at the NYSE 80th market-cap percentile. It uses a minimum of five stocks per leg and 60 valid months per factor in its analysis sample. All 153 survive these rules. These are archive-level screens. The reconstruction applies separate rolling IS eligibility. [JKP construction documentation](https://data.jkpfactors.com/documents/Documentation.pdf) · [Publication replication code](https://github.com/bkelly-lab/ReplicationCrisis)
- **French.** Use the monthly `Mkt-RF` and `RF` columns only; ignore annual rows and convert percentage points to decimal. The first market and T-bill readings become 0.0296 and 0.0022. The source builds a U.S. value-weighted market premium. It is the proposed common CAPM benchmark. The paper names French for its market Sharpe comparison and leaves the exact CAPM input vintage open (pp. 6–7). The benchmark starts six months after the earliest factor observations. [French series definition](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/f-f_factors.html)

The [README](../README.md) lists reproduction commands. Git ignores raw and prepared files.
