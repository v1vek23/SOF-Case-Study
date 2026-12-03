"""Audit Table 2 coverage, missing OOS months, and specification sensitivities."""
import argparse
from collections import Counter
import gzip
from importlib import import_module
import json
from pathlib import Path
from statistics import mean

import numpy as np

from src.capm_selection import alpha_t_statistics, passing_alphas
from src.oos_evaluation import annualized_sharpe

baseline = import_module("experiments.01_table2_baseline")


def inspect(path, panel, benchmark):
    statuses = Counter()
    gap_factors = Counter()
    window_stats = []
    available_month_sharpes = []
    exposure_checks = []
    benchmark_changes = []
    calendar = benchmark.index
    returns = panel.reindex(calendar)
    for line in gzip.open(path, "rt", encoding="utf-8"):
        row = json.loads(line)
        statuses[row["status"]] += 1
        missing = row.get("missing_oos_factors_by_month", {})
        gap_factors.update(factor for factors in missing.values() for factor in factors)
        if missing:
            available = np.array([value for value in row["oos_returns"].values() if value is not None])
            if len(available) >= 2 and available.std(ddof=1) > 0:
                available_month_sharpes.append(annualized_sharpe(available))
        if row["status"] != "scored":
            continue
        ids = row["eligible_factors"]
        training = returns.loc[row["is_start"]:row["formation"], ids].to_numpy()
        market = benchmark.loc[row["is_start"]:row["formation"]]
        # The paper describes the regressor as value-weighted market returns.
        # Measure the counting effect of adding RF without changing any baseline fit.
        raw_market = market["Mkt-RF"] + market["RF"]
        alt = passing_alphas(alpha_t_statistics(training, raw_market.to_numpy())).sum()
        benchmark_changes.append(int(alt) - row["n_t"])
        window_stats.append((row["oos_start"], row["oos_sharpe"], row["n_t"], len(ids)))
        if len(exposure_checks) == 0 or row["formation"] == "2000-12":
            exposure_checks.append(verify_projection(row, training, market["Mkt-RF"].to_numpy(), returns))
    later = [row for row in window_stats if row[0] >= "1963-01"]
    count = len(window_stats)
    all_sharpes = [row[1] for row in window_stats]
    return {
        "status_counts": dict(statuses),
        "gap_factor_cohort_month_counts": dict(gap_factors.most_common()),
        "scorable_partial_cohorts_for_diagnostic_only": len(available_month_sharpes),
        "available_months_only_mean_sharpe": mean(available_month_sharpes) if available_month_sharpes else None,
        "available_months_only_augmented_mean_sharpe": (
            mean(all_sharpes + available_month_sharpes) if available_month_sharpes else None
        ),
        "changed_n_t_with_raw_market_scored": sum(change != 0 for change in benchmark_changes),
        "mean_n_t_change_with_raw_market_scored": mean(benchmark_changes),
        "full_calendar_mean_sharpe": mean(all_sharpes),
        "full_calendar_mean_eligible_factors": mean(row[3] for row in window_stats),
        "full_calendar_scored_cohorts": count,
        "oos_start_1963_or_later_diagnostic": {
            "scored_cohorts": len(later), "mean_sharpe": mean(row[1] for row in later),
            "mean_pcs": mean(row[2] for row in later), "mean_eligible_factors": mean(row[3] for row in later),
        },
        "projection_checks": exposure_checks,
    }


def verify_projection(row, training, market, panel):
    oos = panel.loc[row["oos_start"]:row["oos_end"], row["eligible_factors"]].to_numpy()
    recorded = np.array(list(row["oos_returns"].values()))
    raw_loadings = np.asarray(row["standardized_loadings"]) / np.asarray(row["is_sample_scales"])[:, None]
    direct_pc_return = (oos @ raw_loadings) @ np.asarray(row["pc_weights"])
    np.testing.assert_allclose(direct_pc_return, recorded, atol=1e-11, rtol=1e-10)
    # Multiply all return inputs by 100 to verify correct unit invariance.
    audit = {}
    selected, exposures = baseline.fit_cohort(
        training * 100, market * 100, np.asarray(row["eligible_factors"]), audit
    )
    if audit["n_t"] != row["n_t"] or not selected.all():
        raise AssertionError("Unit conversion changed training selection")
    normalized_replay = (oos * 100) @ exposures
    np.testing.assert_allclose(normalized_replay, recorded, atol=1e-10, rtol=1e-9)
    return {"formation": row["formation"],
            "max_direct_projection_error": float(np.max(np.abs(direct_pc_return - recorded))),
            "max_100x_unit_replay_error": float(np.max(np.abs(normalized_replay - recorded)))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared-dir", type=Path, default=Path("data/prepared"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/table2"))
    args = parser.parse_args()
    french = baseline.load_panel(args.prepared_dir, "french").loc["1926-07":"2020-12"]
    results = {}
    for database in ("jkp", "cz"):
        panel = baseline.load_panel(args.prepared_dir, database)
        for length in (120, 60):
            name = f"{database}_{length}_36"
            results[name] = inspect(args.output_dir / f"{name}.jsonl.gz", panel, french)
    (args.output_dir / "diagnostics.json").write_text(json.dumps(results, indent=2) + "\n")
