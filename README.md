# Factor portfolios and stock size

I reconstructed the Chen–Zimmermann (CZ) and Jensen–Kelly–Pedersen (JKP) results in Table 2 of Bessembinder, Burt, and Hrdlicka’s paper on factor construction. I then used the same rolling portfolio method to compare U.S. micro-cap and large-cap factor portfolios.

## Results

Table 2 compares average annualized out-of-sample Sharpe ratios. Each test window is 36 months.

| Factors | Training months | Published Sharpe | Reconstructed Sharpe |
| --- | ---: | ---: | ---: |
| CZ | 120 | 3.99 | 4.008 |
| JKP | 120 | 1.86 | 1.816 |
| CZ | 60 | 2.78 | 2.949 |
| JKP | 60 | 1.24 | 1.374 |

In the size comparison, micro-cap portfolios had higher average Sharpe ratios at both training lengths.

| Training months | Paired windows | Micro-cap Sharpe | Large-cap Sharpe |
| --- | ---: | ---: | ---: |
| 120 | 645 | 3.889 | 1.637 |
| 60 | 595 | 3.443 | 1.251 |

## Method

Each month, I used the prior 120 or 60 months of factor returns to fit principal component analysis (PCA). PCA combines factors that tend to move together. A CAPM alpha screen sets how many components to keep, up to the number the training data can support. I chose portfolio weights to maximize the training Sharpe ratio, held those weights fixed for the next 36 months, and averaged the Sharpe ratios across test windows.

For the extension, I fit micro-cap and large-cap portfolios separately using the same JKP characteristics, within-size rank-weighting rule, and formation dates. Table 2 uses capped value-weighted tercile spreads.

## Run the project

Use Python 3.12, internet access, and about 2 GiB of free disk space. Run these commands from the repository root. The downloader fetches and verifies the pinned source files.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip --disable-pip-version-check install --no-cache-dir -r requirements-plots.lock
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m src.download_public_data
.venv/bin/python -m src.validate_data
.venv/bin/python -m experiments.table2_audit_fixes
.venv/bin/python -m experiments.verify_table2_audit
.venv/bin/python -m experiments.03_size_bucket_extension
.venv/bin/python -m experiments.verify_size_bucket_extension
.venv/bin/python -m experiments.plot_size_bucket_extension --figure-dir data/submission-check-figures
.venv/bin/python -m unittest discover -s tests -v
```

## Reproducibility notes

The full pipeline was successfully reproduced on macOS 15 (Apple Silicon) using Python 3.12, with all 33 tests passing. Other operating systems have not been independently verified. Small numerical differences may occur across platforms due to differences in numerical libraries.

The project also relies on historical datasets hosted by external providers. If a provider changes or removes a file, the download or checksum verification may fail even if the research code is unchanged.

The runs save detailed results under `data/`. Committed tables and figures are in `outputs/`, and the methodology and full results are in `docs/`.

## Limitations

These results describe historical gross factor performance. They do not establish future profits, executable net returns, or a causal effect of stock size. The cost sensitivity charges changes in factor exposures. It leaves out stock-level trading costs such as spreads, market impact, and borrow fees.

## References

- Bessembinder, Burt, and Hrdlicka, [*Factor Returns and Out-of-Sample Alphas: Factor Construction Matters*](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4281769).
- Chen and Zimmermann, *Open Source Cross-Sectional Asset Pricing*, March 2022 release. OpenAP lists its data under CC BY 4.0.
- Jensen, Kelly, and Pedersen, *Is There a Replication Crisis in Finance?*, February 2022 replication archive. The current JKP project lists its repository data under CC BY-NC 4.0. The legacy archive has separate redistribution considerations.
- Kenneth R. French Data Library, U.S. Fama–French research factors, July 2022 cut.

Source datasets are downloaded from their providers and remain subject to provider terms. The [data manifest](docs/data_manifest.md) gives the exact files, versions, and checksums.
