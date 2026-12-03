"""Rebuild the revised aggregates from saved records and verify the original replay."""
import argparse
import csv
import gzip
import json
import math
from pathlib import Path

from experiments.table2_audit_fixes import FIT_FIELDS, VARIANTS, decade_rows, scored, summarize


def close(actual, expected):
    if actual is None or expected is None:
        return actual is expected
    if isinstance(expected, float):
        return math.isclose(actual, expected, abs_tol=1e-10, rel_tol=1e-10)
    return actual == expected


def verify(directory, original):
    original_rows = {(r["database"], r["is_months"]): r for r in json.loads(original.read_text())}
    summary = json.loads((directory / "summary.json").read_text())
    by_variant = {(r["database"], r["is_months"], r["rank_policy"], r["projection"], r["oos_policy"]): r
                  for r in summary}
    with (directory / "decades.csv").open(newline="") as stream:
        decades = list(csv.DictReader(stream))
    index = {(r["database"], int(r["is_months"]), r["rank_policy"],
              r["projection"], r["oos_policy"], int(r["decade"])): r for r in decades}
    assert len(index) == len(decades)
    for database, length in original_rows:
        for rank, projection, policies in VARIANTS:
            with gzip.open(directory / f"{database}_{length}_{rank}_{projection}.jsonl.gz", "rt") as stream:
                rows = [{k: v for k, v in json.loads(line).items() if k not in FIT_FIELDS} for line in stream]
            for row in rows:
                if row["fit_status"] == "fitted":
                    expected = min(row["n_t"], row["pca_rank"])
                    assert row["retained_pcs"] == expected
                    for policy in policies:
                        result = row["evaluations"][policy]
                        assert len(result["returns"]) == 36
                        if scored(row, policy) and policy != "partial_window":
                            assert result["scored_months"] == 36
            for policy in policies:
                key = (database, length, rank, projection, policy)
                reconstructed = summarize(rows, policy)
                for field, value in reconstructed.items():
                    assert close(value, by_variant[key][field]), (key, field)
                for group in decade_rows(rows, policy):
                    stored = index[key + (group["decade"],)]
                    for field, value in group.items():
                        assert str(value) == stored[field], (key, field)
                if (rank, projection, policy) == ("exclude", "scaled", "complete_block"):
                    old = original_rows[database, length]
                    fields = {"sharpe": "reproduced_sharpe", "mean_retained_scored": "reproduced_mean_pcs",
                              "mean_retained_pct_scored": "reproduced_mean_pc_pct",
                              "scored": "scored_cohorts", "candidates": "candidate_cohorts",
                              "exclusion_reasons": "exclusion_counts"}
                    for current, previous in fields.items():
                        assert close(reconstructed[current], old[previous]), (key, previous)
                    print(f"{database} {length}/36: original conventions reproduce all three metrics and cohort counts")
    assert len(summary) == len(by_variant) == len(original_rows) * sum(len(p) for _, _, p in VARIANTS)
    print(f"Reconstructed {len(summary)} variant summaries and {len(decades)} decade rows from saved cohorts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data/table2-audit-fixes"))
    parser.add_argument("--original-summary", type=Path, default=Path("docs/table2_original_summary.json"))
    args = parser.parse_args()
    verify(args.output_dir, args.original_summary)
