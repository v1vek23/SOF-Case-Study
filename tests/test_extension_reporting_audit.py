"""Regression coverage for requested dimensions, conditioning, and time-block checks."""
import importlib
import unittest

import numpy as np

baseline = importlib.import_module("experiments.01_table2_baseline")
extension = importlib.import_module("experiments.03_size_bucket_extension")


class ExtensionReportingTests(unittest.TestCase):
    def test_fixed_five_reports_requested_dimension_independently_of_capm(self):
        rng = np.random.default_rng(52)
        sample = 1 + rng.normal(0, .2, (60, 70))
        market = rng.normal(size=60)
        names = np.array([str(i) for i in range(70)])
        audit = {}
        baseline.fit_cohort(sample, market, names, audit, rank_policy="cap", component_override=5)
        self.assertEqual((audit["n_t"], audit["requested_pcs"], audit["retained_pcs"]), (70, 5, 5))
        self.assertFalse(audit["rank_limited"])
        audit = {}
        baseline.fit_cohort(sample[:, :3], market, names[:3], audit, rank_policy="cap", component_override=5)
        self.assertEqual((audit["n_t"], audit["requested_pcs"], audit["retained_pcs"]), (3, 5, 3))
        self.assertTrue(audit["rank_limited"])

    def test_condition_quantiles_resist_single_extreme_and_use_reported_counts(self):
        rows = [{"fit_status": "fitted", "condition_number": c, "oos_is_vol_ratio": v, "sharpe": 1,
                 "is_sharpe": 2, "requested_pcs": 5, "retained_pcs": 5}
                for v, c in enumerate([1, 2, 3, 4, 1000], start=1)]
        risk = extension.risk_diagnostics(rows)
        self.assertEqual(risk["median_condition_number"], 3)
        self.assertAlmostEqual(risk["p90_condition_number"], 601.6)
        self.assertEqual(risk["median_oos_is_vol_ratio"], 3)
        self.assertIsNone(risk["vol_ratio_pearson"]["requested_pcs"])

    def test_circular_bootstrap_preserves_pairing_and_full_phase_offsets(self):
        large = np.arange(240, dtype=float)
        micro = large + 2
        micro[50:80] = np.nan
        self.assertEqual(extension.paired_bootstrap(micro, large, 120, circular=True)["interval_95"], [2., 2.])
        phases = extension.phase_summaries(micro - large, 156)
        self.assertEqual(len(phases["phases"]), 156)
        self.assertEqual(sum(phase["pairs"] for phase in phases["phases"]), 210)
        self.assertEqual(phases["mean_range"], [2., 2.])
