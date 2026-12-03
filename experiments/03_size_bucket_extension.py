"""Compare paired micro-cap and large-cap characteristic portfolios."""
import argparse
from collections import Counter
from importlib import import_module
import json
import math
from pathlib import Path
from statistics import fmean

import numpy as np
import pandas as pd

from src.capm_selection import eligibility
from src.oos_evaluation import score_policy
from src.size_segment_data import SEGMENTS, load_size_segments

baseline = import_module("experiments.01_table2_baseline")
TARGET = 0.01
COST_BPS = (0, 10, 25, 50)
SEED = 4281769


def formation_windows(calendar, length):
    for train, test in baseline.windows(calendar, length):
        formation = calendar[train][-1]
        if "1962-12" <= formation <= "2017-12":
            yield train, test


def paired_bootstrap(micro, large, block, draws=2000, seed=SEED, circular=False):
    """Resample aligned chronological positions, retaining gaps in each block."""
    difference = np.asarray(micro) - np.asarray(large)
    n = len(difference)
    rng = np.random.default_rng(seed)
    starts = rng.integers(n if circular else n - block + 1, size=(draws, math.ceil(n / block)))
    indices = (starts[..., None] + np.arange(block)).reshape(draws, -1)[:, :n]
    samples = difference[indices % n] if circular else difference[indices]
    counts = np.isfinite(samples).sum(axis=1)
    means = np.nansum(samples[counts > 0], axis=1) / counts[counts > 0]
    if not len(means):
        raise ValueError("No paired bootstrap draws")
    return {"block_months": block, "circular": circular, "draws": len(means),
            "interval_95": np.quantile(means, [.025, .975]).tolist()}


def phase_summaries(differences, stride):
    """All chronological offsets with no shared months within each phase."""
    phases = []
    for offset in range(stride):
        scores = differences[offset::stride]
        valid = scores[np.isfinite(scores)]
        phases.append({"offset": offset, "pairs": len(valid),
                       "mean_difference": float(valid.mean()) if len(valid) else None})
    means = [phase["mean_difference"] for phase in phases if phase["pairs"]]
    return {"stride": stride, "phases": phases, "mean_range": [min(means), max(means)]}


def risk_diagnostics(group):
    fitted = [r for r in group if r["fit_status"] == "fitted"]
    scored = [r for r in fitted if r.get("sharpe") is not None]
    conditions = np.array([r["condition_number"] for r in fitted])
    ratios = np.array([r["oos_is_vol_ratio"] for r in scored])
    def association(field):
        values = np.array([r[field] for r in scored])
        if len(values) < 2 or np.ptp(values) == 0 or np.ptp(ratios) == 0:
            return None
        return float(np.corrcoef(values, ratios)[0, 1])
    return {
        "median_condition_number": float(np.median(conditions)) if len(conditions) else None,
        "p90_condition_number": float(np.quantile(conditions, .9)) if len(conditions) else None,
        "mean_oos_is_vol_ratio": average(ratios),
        "median_oos_is_vol_ratio": float(np.median(ratios)) if len(ratios) else None,
        "mean_is_sharpe_on_scored": average(r["is_sharpe"] for r in scored),
        "mean_oos_sharpe_on_scored": average(r["sharpe"] for r in scored),
        "vol_ratio_pearson": {field: association(field)
                              for field in ("requested_pcs", "retained_pcs", "condition_number")},
    }


def calendar_metrics(returns):
    if not len(returns) or not np.isfinite(returns).all():
        return {key: None for key in ("annual_mean", "monthly_vol", "annual_vol", "sharpe", "max_drawdown")}
    sd = returns.std(ddof=1)
    drawdown = None
    if np.all(returns > -1):
        wealth = np.r_[1., np.cumprod(1 + returns)]
        drawdown = float(np.min(wealth / np.maximum.accumulate(wealth) - 1))
    return {"annual_mean": float(12 * returns.mean()), "monthly_vol": float(sd), "annual_vol": float(np.sqrt(12) * sd),
            "sharpe": float(np.sqrt(12) * returns.mean() / sd) if sd > 0 else None,
            "max_drawdown": drawdown}


def calendar_path(records, dates, n_factors):
    """Average paired IS-valid vintages, with zero exposure before the first entry."""
    active = np.zeros(len(dates), dtype=int)
    sums = {size: np.zeros(len(dates)) for size in SEGMENTS}
    weights = {size: np.zeros((len(dates), n_factors)) for size in SEGMENTS}
    for record in records:
        if any(record[size]["fit_status"] != "fitted" for size in SEGMENTS):
            continue
        window = record["oos_slice"]
        active[window] += 1
        for size in SEGMENTS:
            sums[size][window] += TARGET * record[size]["returns"]
            weights[size][window] += TARGET * record[size]["aligned_exposures"]
    output = {}
    for size in SEGMENTS:
        axis = active > 0
        path = np.full(len(dates), np.nan)
        path[axis] = sums[size][axis] / active[axis]
        aggregate = weights[size]
        aggregate[axis] /= active[axis, None]
        gross = np.abs(aggregate).sum(axis=1)
        turnover = np.abs(np.diff(np.vstack([np.zeros(n_factors), aggregate]), axis=0)).sum(axis=1)
        sample = dates >= "1963-01"
        costs = {str(bp): calendar_metrics((path - (bp / 10000) * turnover)[sample])
                 for bp in COST_BPS}
        # Optional idle-cash sensitivity preserves the primary path's missing months.
        idle_cash = path.copy()
        idle_cash[~axis] = 0
        cash_costs = {str(bp): calendar_metrics((idle_cash - (bp / 10000) * turnover)[sample])
                      for bp in COST_BPS}
        mean_return = float(np.mean(path[sample]))
        mean_turnover = float(np.mean(turnover[sample]))
        output[size] = {
            "metrics_by_cost_bps": costs,
            "idle_cash_sensitivity": cash_costs if np.any(~axis[sample]) else None,
            "idle_months": dates[sample & ~axis].tolist(),
            "close_out_cost_by_bps": {str(bp): float(bp / 10000 * gross[-1]) for bp in COST_BPS},
            "break_even_bps": 10000 * mean_return / mean_turnover if mean_return > 0 and mean_turnover > 0 else None,
            "idle_cash_break_even_bps": (
                10000 * float(np.mean(idle_cash[sample])) / mean_turnover
                if np.any(~axis[sample]) and np.mean(idle_cash[sample]) > 0 and mean_turnover > 0 else None
            ),
            "mean_gross_exposure": float(gross[sample].mean()), "mean_turnover": mean_turnover,
            "calendar": [{"month": date, "active": int(count), "return": float(r) if np.isfinite(r) else None,
                          "gross_exposure": float(g), "turnover": float(t)}
                         for date, count, r, g, t in zip(dates[sample], active[sample], path[sample],
                                                         gross[sample], turnover[sample])],
        }
    return output


def average(values):
    values = list(values)
    return fmean(values) if values else None


def pair_summary(records):
    paired = [r for r in records if all(r[s].get("sharpe") is not None for s in SEGMENTS)]
    means = {s: average(r[s]["sharpe"] for r in paired) for s in SEGMENTS}
    return {"pairs": len(paired), "micro": means["micro"], "large": means["large"],
            "difference": average(r["micro"]["sharpe"] - r["large"]["sharpe"] for r in paired)}


def assess(panel, market, length, fixed=None):
    dates = market.index.to_numpy()
    if list(dates) != list(pd.period_range(dates[0], dates[-1], freq="M").astype(str)):
        raise ValueError("Noncontiguous benchmark calendar")
    ids = panel["micro"].columns.intersection(panel["large"].columns).sort_values()
    names = ids.to_numpy()
    data = {s: panel[s].reindex(index=market.index, columns=ids).to_numpy() for s in SEGMENTS}
    records = []
    prior = {}
    for train, test in formation_windows(dates, length):
        joint = np.logical_and(*(eligibility(data[s][train])[1] for s in SEGMENTS))
        row = {"formation": dates[train][-1], "is_start": dates[train][0],
               "oos_dates": dates[test].tolist(), "oos_slice": test, "joint_ids": names[joint].tolist()}
        for size in SEGMENTS:
            audit = {}
            row[size] = audit
            try:
                _, exposures = baseline.fit_cohort(data[size][train][:, joint], market.to_numpy()[train],
                                                   names[joint], audit, rank_policy="cap",
                                                   component_override=fixed)
            except ValueError as exc:
                audit["fit_status"] = str(exc)
                prior.pop(size, None)
                continue
            except np.linalg.LinAlgError:
                audit["fit_status"] = "svd_failed"
                prior.pop(size, None)
                continue
            oos, held, missing = score_policy(data[size][test][:, joint], exposures, "zero_contribution")
            aligned = np.zeros(len(ids))
            aligned[joint] = exposures
            last = prior.get(size)
            cosine = None if last is None else float(np.clip(
                (aligned @ last) / (np.linalg.norm(aligned) * np.linalg.norm(last)), -1, 1
            ))
            prior[size] = aligned
            eigen = audit["retained_eigenvalues"]
            audit.update(fit_status="fitted", evaluation_status=oos["status"], sharpe=oos["sharpe"],
                         returns=np.array(oos["returns"], dtype=float), aligned_exposures=aligned,
                         held_missing_cells=int(missing.sum()),
                         missing_by_month={date: names[joint][held][mask].tolist()
                                           for date, mask in zip(row["oos_dates"], missing) if mask.any()},
                         condition_number=eigen[0] / eigen[-1],
                         oos_is_vol_ratio=float(np.std(oos["returns"], ddof=1))
                         if oos["sharpe"] is not None else None,
                         gross=float(TARGET * np.abs(aligned).sum()), adjacent_cosine=cosine)
        records.append(row)
    result = pair_summary(records)
    cash = [{s: {"sharpe": 0 if r[s]["fit_status"] == "zero_pcs" else r[s].get("sharpe")}
             for s in SEGMENTS} for r in records]
    result["cash_as_zero"] = pair_summary(cash)
    result["subperiods"] = {
        f"{start}–{end}": pair_summary([r for r in records if start <= int(r["oos_dates"][0][:4]) <= end])
        for start, end in ((1963, 1979), (1980, 1999), (2000, 2018))
    }
    result["formations"] = len(records)
    counts = [len(r["joint_ids"]) for r in records]
    result["joint_size"] = {"min": min(counts), "mean": fmean(counts), "max": max(counts),
                            "changed_months": sum(a["joint_ids"] != b["joint_ids"]
                                                  for a, b in zip(records, records[1:]))}
    result["segments"] = {}
    for s in SEGMENTS:
        group = [r[s] for r in records]
        status = Counter(r.get("evaluation_status", r["fit_status"]) for r in group)
        result["segments"][s] = {
            "statuses": dict(status),
            "mean_capm_significant": average(r["n_t"] for r in group if "n_t" in r),
            "mean_requested": average(r["requested_pcs"] for r in group if "requested_pcs" in r),
            **risk_diagnostics(group),
            "mean_retained_fitted": average(r["retained_pcs"] for r in group if r["fit_status"] == "fitted"),
            "mean_retained_scored": average(r["retained_pcs"] for r in group if r.get("sharpe") is not None),
            "mean_rank": average(r["pca_rank"] for r in group if "pca_rank" in r),
            "mean_condition_number": average(r["condition_number"] for r in group if "condition_number" in r),
            "mean_gross": average(r["gross"] for r in group if "gross" in r),
            "mean_adjacent_cosine": average(r["adjacent_cosine"] for r in group if r.get("adjacent_cosine") is not None),
            "rank_limited": sum(r.get("rank_limited", False) for r in group),
            "missing_cells": sum(r.get("held_missing_cells", 0) for r in group),
        }
    if fixed is None:
        vals = [np.array([r[s].get("sharpe") for r in records], dtype=float) for s in SEGMENTS]
        result["bootstrap"] = [paired_bootstrap(*vals, block) for block in (36, 60)]
        result["bootstrap"] += [paired_bootstrap(*vals, 120, circular=wrap) for wrap in (False, True)]
        differences = vals[0] - vals[1]
        result["nonoverlapping_phases"] = {
            "oos_only": phase_summaries(differences, 36),
            "is_and_oos": phase_summaries(differences, length + 36),
        }
        result["calendar"] = calendar_path(records, dates, len(ids))
    return result, records


def write_cohorts(path, records):
    import gzip

    with gzip.open(path, "wt", compresslevel=3) as handle:
        for record in records:
            serial = {k: v for k, v in record.items() if k != "oos_slice"}
            for size in SEGMENTS:
                segment = serial[size]
                serial[size] = {k: v for k, v in segment.items() if k != "aligned_exposures"}
                if "returns" in segment:
                    serial[size]["returns"] = [float(v) if np.isfinite(v) else None for v in segment["returns"]]
            handle.write(json.dumps(serial, allow_nan=False, separators=(",", ":")) + "\n")


def run(raw, prepared, output):
    panel, coverage = load_size_segments(raw)
    market = baseline.load_panel(prepared, "french")["Mkt-RF"].loc["1926-07":"2020-12"]
    output.mkdir(parents=True, exist_ok=True)
    results = {"source_coverage": coverage, "horizons": {}}
    for length in (120, 60):
        if sum(1 for _ in formation_windows(market.index.to_numpy(), length)) != 661:
            raise ValueError("Expected 661 historical formation dates")
        result, records = assess(panel, market, length)
        write_cohorts(output / f"cohorts_{length}_36.jsonl.gz", records)
        fixed, fixed_records = assess(panel, market, length, fixed=5)
        write_cohorts(output / f"cohorts_{length}_36_fixed_five.jsonl.gz", fixed_records)
        matched_dates = {r["formation"] for r in records if all(r[s].get("sharpe") is not None for s in SEGMENTS)}
        fixed["on_primary_paired_dates"] = pair_summary([r for r in fixed_records if r["formation"] in matched_dates])
        result["fixed_five"] = fixed
        results["horizons"][str(length)] = result
        print(f"{length}/36: {result['pairs']} pairs, micro {result['micro']:.6f}, "
              f"large {result['large']:.6f}, difference {result['difference']:.6f}", flush=True)
    (output / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--prepared-dir", type=Path, default=Path("data/prepared"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/extension-audit-fixes"))
    args = parser.parse_args()
    run(args.raw_dir, args.prepared_dir, args.output_dir)
