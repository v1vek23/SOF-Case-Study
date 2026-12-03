"""Independent headline regression using the saved monthly returns, not production summaries."""
import gzip
import json
import math
import os
from pathlib import Path
from statistics import fmean, stdev
import unittest


EXPECTED = {
    ("jkp", 120): (1.816, 22.35, 18.62),
    ("jkp", 60): (1.374, 13.57, 10.73),
    ("cz", 120): (4.008, 40.53, 28.98),
    ("cz", 60): (2.949, 26.01, 17.27),
}


class Table2GoldenTests(unittest.TestCase):
    def test_corrected_primary_golden_values(self):
        root = Path(os.environ.get("TABLE2_AUDIT_DIR", "data/table2-audit-fixes"))
        for (database, length), expected in EXPECTED.items():
            with self.subTest(database=database, length=length):
                scores, counts, shares = [], [], []
                with gzip.open(root / f"{database}_{length}_cap_scaled.jsonl.gz", "rt") as records:
                    for line in records:
                        cohort = json.loads(line)
                        eligible = len(cohort["eligible_factors"])
                        if eligible and "n_t" in cohort:
                            requested = sum(t is not None and t >= 3 for t in cohort["alpha_t"])
                            self.assertEqual(requested, cohort["n_t"])
                            counts.append(requested)
                            shares.append(100 * requested / eligible)
                        evaluation = cohort.get("evaluations", {}).get("zero_contribution")
                        if evaluation and evaluation["status"] == "scored":
                            values = evaluation["returns"]
                            self.assertEqual(len(values), 36)
                            scores.append(math.sqrt(12) * fmean(values) / stdev(values))
                actual = (round(fmean(scores), 3), round(fmean(counts), 2), round(fmean(shares), 2))
                self.assertEqual(actual, expected)
