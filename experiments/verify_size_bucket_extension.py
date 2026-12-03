"""Independently rebuild extension metrics from the saved cohort evidence."""
import argparse
import gzip
import json
import math
from pathlib import Path
from statistics import fmean, stdev

import numpy as np


def check(actual, expected):
    if actual is None or expected is None:
        if actual is not expected:
            raise AssertionError((actual, expected))
    elif not math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-10):
        raise AssertionError((actual, expected))


def records(path):
    with gzip.open(path, "rt") as handle:
        return [json.loads(line) for line in handle]


def scored_pairs(rows):
    pairs = {}
    for row in rows:
        values = []
        for size in ("micro", "large"):
            segment = row[size]
            if segment.get("sharpe") is None:
                continue
            returns = segment["returns"]
            assert len(returns) == len(row["oos_dates"]) == 36
            value = math.sqrt(12) * fmean(returns) / stdev(returns)
            check(value, segment["sharpe"])
            values.append(value)
        if len(values) == 2:
            pairs[row["formation"]] = values
    return pairs


def check_means(pairs, target):
    assert len(pairs) == target["pairs"]
    check(fmean(a for a, _ in pairs.values()), target["micro"])
    check(fmean(b for _, b in pairs.values()), target["large"])
    check(fmean(a - b for a, b in pairs.values()), target["difference"])


def check_uncertainty(rows, pairs, summary, length):
    calendar = [a - b if date in pairs else None
                for date in (r["formation"] for r in rows)
                for a, b in [pairs.get(date, (0, 0))]]
    n = len(calendar)
    for item in summary["bootstrap"]:
        block = item["block_months"]
        wrapping = item.get("circular", False)
        rng = np.random.default_rng(4281769)
        runs = []
        for _ in range(2000):
            starts = rng.integers(n if wrapping else n - block + 1, size=math.ceil(n / block))
            values = [calendar[(int(start) + shift) % n] for start in starts for shift in range(block)][:n]
            valid = [value for value in values if value is not None]
            if valid:
                runs.append(fmean(valid))
        assert len(runs) == item["draws"]
        for actual, expected in zip(np.percentile(runs, [2.5, 97.5]), item["interval_95"]):
            check(actual, expected)
    for label, stride in (("oos_only", 36), ("is_and_oos", length + 36)):
        phases = summary["nonoverlapping_phases"][label]
        assert phases["stride"] == len(phases["phases"]) == stride
        phase_means = []
        for offset, item in enumerate(phases["phases"]):
            valid = [x for x in calendar[offset::stride] if x is not None]
            assert item["offset"] == offset and item["pairs"] == len(valid)
            value = fmean(valid) if valid else None
            check(value, item["mean_difference"])
            if value is not None:
                phase_means.append(value)
        for actual, expected in zip((min(phase_means), max(phase_means)), phases["mean_range"]):
            check(actual, expected)


def check_calendar(rows, summary, ids):
    dates = [month["month"] for month in summary["calendar"]["micro"]["calendar"]]
    assert len(dates) == 696
    month_index = {month: i for i, month in enumerate(dates)}
    factor_index = {factor: i for i, factor in enumerate(ids)}
    paired_fits = [row for row in rows if all(row[s]["fit_status"] == "fitted" for s in ("micro", "large"))]
    for size, target in summary["calendar"].items():
        active = np.zeros(len(dates), dtype=int)
        returns = np.zeros(len(dates))
        summed = np.zeros((len(dates), len(ids)))
        for row in paired_fits:
            indexes = [month_index[d] for d in row["oos_dates"]]
            columns = [factor_index[f] for f in row["joint_ids"]]
            active[indexes] += 1
            returns[indexes] += .01 * np.array(row[size]["returns"])
            summed[np.ix_(indexes, columns)] += .01 * np.array(row[size]["factor_exposures"])
        valid = active > 0
        returns[valid] /= active[valid]
        summed[valid] /= active[valid, None]
        gross = np.abs(summed).sum(axis=1)
        turnover = np.abs(np.diff(summed, axis=0, prepend=np.zeros((1, len(ids))))).sum(axis=1)
        for i, row in enumerate(target["calendar"]):
            assert row["active"] == active[i]
            check(row["return"], float(returns[i]) if valid[i] else None)
            check(row["gross_exposure"], float(gross[i]))
            check(row["turnover"], float(turnover[i]))
        scenarios = target["idle_cash_sensitivity"] or target["metrics_by_cost_bps"]
        for bps, metrics in scenarios.items():
            charge = int(bps) / 10000
            net = returns - charge * turnover
            check(12 * fmean(net), metrics["annual_mean"])
            check(stdev(net), metrics["monthly_vol"])
            check(math.sqrt(12) * stdev(net), metrics["annual_vol"])
            check(math.sqrt(12) * fmean(net) / stdev(net), metrics["sharpe"])
            wealth = np.r_[1., np.cumprod(1 + net)]
            drawdown = np.min(wealth / np.maximum.accumulate(wealth) - 1) if np.all(net > -1) else None
            check(drawdown, metrics["max_drawdown"])
            check(charge * gross[-1], target["close_out_cost_by_bps"][bps])


def verify(directory, original=None):
    results = json.loads((directory / "results.json").read_text())
    for length, summary in results["horizons"].items():
        name = f"cohorts_{length}_36"
        rows = records(directory / f"{name}.jsonl.gz")
        fixed = records(directory / f"{name}_fixed_five.jsonl.gz")
        assert len(rows) == len(fixed) == 661
        paired = scored_pairs(rows)
        fixed_pairs = scored_pairs(fixed)
        check_means(paired, summary)
        check_means(fixed_pairs, summary["fixed_five"])
        check_means({date: pair for date, pair in fixed_pairs.items() if date in paired},
                    summary["fixed_five"]["on_primary_paired_dates"])
        for group in (rows, fixed):
            for row in group:
                for size in ("micro", "large"):
                    segment = row[size]
                    count = sum(t is not None and t >= 3 for t in segment["alpha_t"])
                    assert segment["n_t"] == count
                    assert segment["requested_pcs"] == (5 if group is fixed else count)
                    assert segment["rank_limited"] == (segment["requested_pcs"] > segment["pca_rank"])
                    if segment["fit_status"] == "fitted":
                        assert segment["retained_pcs"] == min(segment["requested_pcs"], segment["pca_rank"])
                        eigen = segment["retained_eigenvalues"]
                        check(eigen[0] / eigen[-1], segment["condition_number"])
        check_uncertainty(rows, paired, summary, int(length))
        check_calendar(rows, summary, results["source_coverage"]["factor_ids"])
        if original:
            old_rows = records(original / f"{name}.jsonl.gz")
            assert len(old_rows) == len(rows)
            for old, new in zip(old_rows, rows):
                assert old["formation"] == new["formation"]
                for size in ("micro", "large"):
                    for field in ("factor_exposures", "pc_weights", "returns", "sharpe"):
                        assert old[size].get(field) == new[size].get(field), (size, field, old["formation"])
            print(f"{length}/36: original primary weights, exposures and returns unchanged exactly")
        print(f"{length}/36: verified {len(paired)} primary pairs, {len(fixed_pairs)} fixed-five pairs "
              "and fixed five on primary dates, calendar path, charges, bootstrap and phase sensitivities")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data/extension-audit-fixes"))
    parser.add_argument("--original-dir", type=Path)
    args = parser.parse_args()
    verify(args.output_dir, args.original_dir)
