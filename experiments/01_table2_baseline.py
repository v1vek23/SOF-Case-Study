"""Run the original Table 2 reconstruction using prepared returns."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
from statistics import mean

import numpy as np
import pandas as pd

from src.capm_selection import alpha_t_statistics, eligibility, passing_alphas
from src.oos_evaluation import annualized_sharpe, evaluate_returns
from src.portfolio_optimization import full_covariance_weights, tangency_weights
from src.rolling_pca import fit_correlation_pca


PUBLISHED = {
    ("jkp", 120): (1.86, 22.2, 18.4),
    ("jkp", 60): (1.24, 13.5, 10.7),
    ("cz", 120): (3.99, 40.4, 28.5),
    ("cz", 60): (2.78, 25.9, 17.0),
}
OOS_LENGTH = 36


def windows(calendar, training_length):
    """Yield positional slices on the common, contiguous monthly calendar."""
    for end in range(training_length, len(calendar) - OOS_LENGTH + 1):
        yield slice(end - training_length, end), slice(end, end + OOS_LENGTH)


def load_panel(prepared, name):
    rows = pd.read_csv(prepared / f"{name}.csv")
    return rows.pivot(index="month", columns="factor", values="return_decimal")


def fit_cohort(training, market, names, audit, *, rank_policy="exclude", projection="scaled", component_override=None):
    complete, varying = eligibility(training)
    audit["incomplete_is_factors"] = names[~complete].tolist()
    audit["constant_is_factors"] = names[complete & ~varying].tolist()
    names = names[varying]
    audit["eligible_factors"] = names.tolist()
    if not len(names):
        raise ValueError("no_eligible_factors")
    training = training[:, varying]
    t = alpha_t_statistics(training, market)
    audit["alpha_t"] = [float(x) if np.isfinite(x) else None for x in t]
    audit["invalid_capm_factors"] = names[~np.isfinite(t)].tolist()
    if audit["invalid_capm_factors"]:
        raise ValueError("invalid_capm_statistic")
    passing = passing_alphas(t)
    count = int(passing.sum())
    audit.update(n_t=count, significant_factors=names[passing].tolist(),
                 strict_count=int((t > 3).sum()), absolute_count=int((np.abs(t) >= 3).sum()))
    requested = count if component_override is None else component_override
    audit["requested_pcs"] = requested
    if not requested and rank_policy == "exclude":
        raise ValueError("zero_pcs")
    pca = fit_correlation_pca(training)
    audit["pca_rank"] = pca.rank
    audit["full_factor_covariance_rank_deficient"] = pca.rank < len(names)
    audit["eigenvalue_threshold"] = pca.eigenvalue_threshold
    audit["rank_limited"] = pca.rank < requested
    if not requested:
        raise ValueError("zero_pcs")
    if pca.rank < requested and rank_policy == "exclude":
        raise ValueError("rank_below_requested_components")
    retained = min(requested, pca.rank)
    if not retained:
        raise ValueError("zero_numerical_rank")
    if projection == "raw":
        raw_loadings = pca.loadings[:, :retained]
        weights = full_covariance_weights(training @ raw_loadings)
    else:
        raw_loadings = pca.raw_loadings(retained)
        weights = tangency_weights(pca.means @ raw_loadings, pca.eigenvalues[:retained])
    exposures = raw_loadings @ weights
    if not np.isfinite(exposures).all() or not np.any(exposures):
        raise ValueError("invalid_factor_exposures")
    training_returns = training @ exposures
    if not np.isclose(training_returns.std(ddof=1), 1, rtol=1e-8):
        raise ValueError("invalid_training_normalization")
    audit.update(is_means=pca.means.tolist(), is_sample_scales=pca.scales.tolist(),
                 standardized_loadings=pca.loadings[:, :retained].tolist(),
                 retained_eigenvalues=pca.eigenvalues[:retained].tolist(),
                 pc_weights=weights.tolist(), factor_exposures=exposures.tolist(),
                 retained_pcs=retained, is_sharpe=annualized_sharpe(training_returns))
    return varying, exposures


def cohort_audits(panel, benchmark, length):
    calendar = benchmark.index.to_numpy()
    if len(calendar) != len(pd.period_range(calendar[0], calendar[-1], freq="M")):
        raise ValueError("Noncontiguous benchmark calendar")
    factors = panel.columns.to_numpy()
    matrix = panel.reindex(benchmark.index).to_numpy()
    market = benchmark.to_numpy()
    for train, test in windows(calendar, length):
        dates = calendar[test]
        audit = {"is_start": calendar[train][0], "formation": calendar[train][-1],
                 "oos_start": dates[0], "oos_end": dates[-1],
                 "oos_returns": dict.fromkeys(dates)}
        try:
            selected, exposures = fit_cohort(matrix[train], market[train], factors, audit)
            portfolio, held, missing = evaluate_returns(matrix[test][:, selected], exposures)
            held_names = factors[selected][held]
            audit["missing_oos_factors_by_month"] = {
                key: held_names[mask].tolist() for key, mask in zip(dates, missing) if mask.any()
            }
            audit["oos_returns"] = {
                key: float(r) if np.isfinite(r) else None for key, r in zip(dates, portfolio)
            }
            audit["oos_sharpe"] = annualized_sharpe(portfolio)
            audit["status"] = "scored"
        except ValueError as exc:
            audit["status"] = str(exc)
        except np.linalg.LinAlgError:
            audit["status"] = "svd_failed"
        yield audit


def summarize(database, length, audits):
    rows = list(audits)
    scored = [row for row in rows if row["status"] == "scored"]
    fits = [row for row in rows if "retained_pcs" in row]
    missing = [row for row in fits if row["status"] == "incomplete_oos_returns"]
    if not scored:
        raise ValueError(f"No scored cohorts for {database} {length}")
    published_sharpe, published_count, published_pct = PUBLISHED[database, length]
    return {
        "database": database, "is_months": length, "oos_months": OOS_LENGTH,
        "formation_start": rows[0]["formation"], "formation_end": rows[-1]["formation"],
        "candidate_cohorts": len(rows), "scored_cohorts": len(scored),
        "published_sharpe": published_sharpe, "reproduced_sharpe": mean(r["oos_sharpe"] for r in scored),
        "published_mean_pcs": published_count, "reproduced_mean_pcs": mean(r["retained_pcs"] for r in scored),
        "published_mean_pc_pct": published_pct,
        "reproduced_mean_pc_pct": mean(100 * r["retained_pcs"] / len(r["eligible_factors"]) for r in scored),
        "mean_eligible_scored": mean(len(r["eligible_factors"]) for r in scored),
        "mean_pcs_all_valid_fits": mean(r["retained_pcs"] for r in fits),
        "mean_pc_pct_all_valid_fits": mean(100 * r["retained_pcs"] / len(r["eligible_factors"]) for r in fits),
        "missing_oos_cohorts": len(missing),
        "missing_cohort_months": sum(len(r["missing_oos_factors_by_month"]) for r in missing),
        "missing_oos_mean_pcs": mean(r["retained_pcs"] for r in missing) if missing else None,
        "full_covariance_rank_deficient": sum(r.get("full_factor_covariance_rank_deficient", False) for r in rows),
        "exact_threshold_counts_changed": sum(r.get("strict_count") != r.get("n_t") for r in rows),
        "mean_absolute_screen_count_scored": mean(r["absolute_count"] for r in scored),
        "exclusion_counts": dict(Counter(r["status"] for r in rows if r["status"] != "scored")),
    }


def run(prepared, output, databases):
    output.mkdir(parents=True, exist_ok=True)
    market = load_panel(prepared, "french")["Mkt-RF"].loc["1926-07":"2020-12"]
    summaries = []
    for database in databases:
        panel = load_panel(prepared, database)
        for length in (120, 60):
            path = output / f"{database}_{length}_36.jsonl.gz"
            # Keep compact index records in memory; the large fit matrices go straight to disk.
            omitted = {"standardized_loadings", "is_means", "is_sample_scales",
                       "factor_exposures", "pc_weights", "retained_eigenvalues", "alpha_t", "oos_returns"}
            with gzip.open(path, "wt", encoding="utf-8") as handle:
                def write_audits():
                    for audit in cohort_audits(panel, market, length):
                        handle.write(json.dumps(audit, allow_nan=False, separators=(",", ":")) + "\n")
                        yield {key: val for key, val in audit.items() if key not in omitted}
                result = summarize(database, length, write_audits())
            summaries.append(result)
            print(json.dumps(result), flush=True)
    with (output / "summary.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    (output / "summary.json").write_text(json.dumps(summaries, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared-dir", type=Path, default=Path("data/prepared"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/table2"))
    parser.add_argument("--database", choices=("jkp", "cz"), action="append")
    args = parser.parse_args()
    run(args.prepared_dir, args.output_dir, args.database or ("jkp", "cz"))
