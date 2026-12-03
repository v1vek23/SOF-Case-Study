"""Reconstruct Table 2 under explicit rank, projection and OOS conventions."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from importlib import import_module
import json
from pathlib import Path
from statistics import mean

import numpy as np
import pandas as pd

from src.oos_evaluation import score_policy

baseline = import_module("experiments.01_table2_baseline")
PRIMARY_CONVENTION = ("cap", "scaled", "zero_contribution")
POLICIES = ("complete_block", "zero_contribution", "partial_window")
VARIANTS = (
    ("cap", "scaled", POLICIES),
    ("exclude", "scaled", POLICIES),
    ("cap", "raw", ("zero_contribution",)),
)
FIT_FIELDS = {"alpha_t", "is_means", "is_sample_scales", "standardized_loadings",
              "retained_eigenvalues", "pc_weights", "factor_exposures", "significant_factors",
              "incomplete_is_factors", "constant_is_factors"}


def cohort_records(panel, market, length, rank_policy, projection, policies):
    dates = market.index.to_numpy()
    if list(dates) != list(pd.period_range(dates[0], dates[-1], freq="M").astype(str)):
        raise ValueError("Noncontiguous market calendar")
    returns = panel.reindex(market.index).to_numpy()
    factors = panel.columns.to_numpy()
    for train, test in baseline.windows(dates, length):
        evaluation_dates = dates[test].tolist()
        row = {"formation": dates[train][-1], "is_start": dates[train][0],
               "oos_dates": evaluation_dates, "rank_policy": rank_policy, "projection": projection}
        try:
            eligible, exposures = baseline.fit_cohort(
                returns[train], market.to_numpy()[train], factors, row,
                rank_policy=rank_policy, projection=projection,
            )
        except ValueError as exc:
            row["fit_status"] = str(exc)
        except np.linalg.LinAlgError:
            row["fit_status"] = "svd_failed"
        else:
            row["fit_status"] = "fitted"
            row["evaluations"] = {}
            for policy in policies:
                evaluation, held, missing = score_policy(returns[test][:, eligible], exposures, policy)
                row["evaluations"][policy] = evaluation
            held_factors = factors[eligible][held]
            row["missing_oos_factors_by_month"] = {
                month: held_factors[mask].tolist()
                for month, mask in zip(evaluation_dates, missing) if mask.any()
            }
        yield row


def average(values):
    values = list(values)
    return mean(values) if values else None


def scored(row, policy):
    return row.get("evaluations", {}).get(policy, {}).get("status") == "scored"


def summarize(rows, policy):
    eligible = [r for r in rows if r.get("eligible_factors") and r.get("n_t") is not None]
    selected = [r for r in rows if scored(r, policy)]
    sharpes = [r["evaluations"][policy]["sharpe"] for r in selected]
    gaps = [r for r in rows if r.get("missing_oos_factors_by_month")]
    zero = sum(r.get("n_t") == 0 for r in eligible)
    months = [r["evaluations"][policy]["scored_months"] for r in selected]
    return {
        "candidates": len(rows), "count_eligible": len(eligible), "scored": len(selected),
        "mean_requested": average(r["n_t"] for r in eligible),
        "mean_requested_pct": average(100 * r["n_t"] / len(r["eligible_factors"]) for r in eligible),
        "mean_retained_fitted": average(r["retained_pcs"] for r in rows if r["fit_status"] == "fitted"),
        "mean_retained_scored": average(r["retained_pcs"] for r in selected),
        "mean_retained_pct_scored": average(100 * r["retained_pcs"] / len(r["eligible_factors"]) for r in selected),
        "sharpe": average(sharpes), "sharpe_zero_pc_as_zero": average(sharpes + [0.0] * zero),
        "zero_pc": zero, "rank_limited": sum(r.get("rank_limited", False) for r in rows),
        "missing_oos": len(gaps),
        "missing_oos_months": sum(len(r["missing_oos_factors_by_month"]) for r in gaps),
        "partial_scored": sum(m < 36 for m in months), "min_scored_months": min(months, default=None),
        "exclusion_reasons": dict(Counter(
            r.get("evaluations", {}).get(policy, {}).get("status", r["fit_status"])
            for r in rows if not scored(r, policy)
        )),
    }


def decade_rows(rows, policy):
    cohorts = defaultdict(list)
    for row in rows:
        cohorts[int(row["formation"][:4]) // 10 * 10].append(row)
    for decade, group in sorted(cohorts.items()):
        count = sum(scored(r, policy) for r in group)
        yield {"decade": decade, "candidates": len(group), "scored": count,
               "excluded": len(group) - count, "inclusion_pct": 100 * count / len(group),
               "exclusion_pct": 100 * (len(group) - count) / len(group), "no_scored_cohorts": count == 0}


def exclusion_spans(rows, policy):
    groups = []
    for row in rows:
        if scored(row, policy):
            if groups and groups[-1].get("open"):
                del groups[-1]["open"]
        elif groups and groups[-1].get("open"):
            groups[-1]["last"] = row["formation"]
            groups[-1]["count"] += 1
        else:
            groups.append({"first": row["formation"], "last": row["formation"], "count": 1, "open": True})
    for group in groups:
        group.pop("open", None)
    return groups


def comparison_on_cz_dates(jkp, cz):
    matched = {row["formation"]: scored(row, "complete_block") for row in cz}
    comparison = {True: [], False: []}
    for row in jkp:
        if scored(row, "complete_block") and row["formation"] in matched:
            comparison[matched[row["formation"]]].append(row["evaluations"]["complete_block"]["sharpe"])
    return {label: {"cohorts": len(comparison[key]), "mean_sharpe": average(comparison[key])}
            for key, label in ((True, "cz_scored"), (False, "cz_excluded"))}


def save_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(prepared, output):
    output.mkdir(parents=True, exist_ok=True)
    market = baseline.load_panel(prepared, "french")["Mkt-RF"].loc["1926-07":"2020-12"]
    summaries, decades, originals, spans = [], [], {}, {}
    for database in ("jkp", "cz"):
        panel = baseline.load_panel(prepared, database)
        for length in (120, 60):
            for rank_policy, projection, policies in VARIANTS:
                name = f"{database}_{length}_{rank_policy}_{projection}"
                rows = []
                with gzip.open(output / f"{name}.jsonl.gz", "wt", compresslevel=3) as handle:
                    for record in cohort_records(panel, market, length, rank_policy, projection, policies):
                        handle.write(json.dumps(record, allow_nan=False, separators=(",", ":")) + "\n")
                        rows.append({k: v for k, v in record.items() if k not in FIT_FIELDS})
                if rank_policy == "exclude":
                    originals[database, length] = rows
                    spans[f"{database}_{length}"] = exclusion_spans(rows, "complete_block")
                for policy in policies:
                    identity = {"database": database, "is_months": length, "rank_policy": rank_policy,
                                "projection": projection, "oos_policy": policy}
                    published = baseline.PUBLISHED[database, length]
                    summary = identity | dict(zip(("published_sharpe", "published_pcs", "published_pct"), published))
                    summaries.append(summary | summarize(rows, policy))
                    decades.extend(identity | row for row in decade_rows(rows, policy))
    (output / "diagnostics.json").write_text(json.dumps({
        "original_exclusion_spans": spans,
        "jkp_on_original_cz_dates": {length: comparison_on_cz_dates(originals["jkp", length], originals["cz", length])
                                    for length in (120, 60)},
    }, indent=2) + "\n")
    (output / "summary.json").write_text(json.dumps(summaries, indent=2) + "\n")
    primary = [row for row in summaries
               if (row["rank_policy"], row["projection"], row["oos_policy"]) == PRIMARY_CONVENTION]
    save_csv(output / "primary_summary.csv", primary)
    (output / "primary_summary.json").write_text(json.dumps(primary, indent=2) + "\n")
    save_csv(output / "summary.csv", summaries)
    save_csv(output / "decades.csv", decades)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared-dir", type=Path, default=Path("data/prepared"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/table2-audit-fixes"))
    args = parser.parse_args()
    run(args.prepared_dir, args.output_dir)
