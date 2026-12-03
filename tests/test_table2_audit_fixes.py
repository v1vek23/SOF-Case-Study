"""Focused regression tests for the audit policies."""
from importlib import import_module
import unittest

import numpy as np
import pandas as pd

from experiments.table2_audit_fixes import cohort_records, decade_rows, exclusion_spans, summarize
from src.oos_evaluation import score_policy
from src.portfolio_optimization import full_covariance_weights

baseline = import_module("experiments.01_table2_baseline")


class AuditFixTests(unittest.TestCase):
    def test_rank_cap_with_more_factors_than_months(self):
        rng = np.random.default_rng(4)
        training = 1 + rng.normal(0, .2, (60, 75))
        market = rng.normal(size=60)
        names = np.array([str(i) for i in range(75)])
        audit = {}
        baseline.fit_cohort(training, market, names, audit, rank_policy="cap")
        self.assertEqual((audit["n_t"], audit["pca_rank"], audit["retained_pcs"]), (75, 59, 59))
        self.assertGreater(min(audit["retained_eigenvalues"]), audit["eigenvalue_threshold"])
        with self.assertRaisesRegex(ValueError, "rank_below_requested_components"):
            baseline.fit_cohort(training, market, names, {})

    def test_missing_policies_hold_exposures_fixed(self):
        oos = np.tile([1., 3.], (36, 1))
        oos[:, 0] += np.arange(36)
        exposures = np.array([2., -1.])
        actual = oos @ exposures
        oos[2, 1] = np.nan
        oos[10] = np.nan
        full, _, _ = score_policy(oos, exposures, "complete_block")
        partial, _, _ = score_policy(oos, exposures, "partial_window")
        zero, _, _ = score_policy(oos, exposures, "zero_contribution")
        self.assertEqual(full["status"], "incomplete_oos_returns")
        self.assertEqual(partial["scored_months"], 34)
        self.assertIsNone(partial["returns"][2])
        self.assertEqual(zero["scored_months"], 36)
        actual[2] += 3.
        actual[10] = 0.
        np.testing.assert_allclose(zero["returns"], actual)

    def test_training_fit_unchanged_by_future_market_and_factor_gaps(self):
        rng = np.random.default_rng(15)
        dates = pd.period_range("2000-01", periods=96, freq="M").astype(str)
        returns = pd.DataFrame(.1 + rng.normal(0, .04, (96, 2)), index=dates, columns=["a", "b"])
        market = pd.Series(rng.normal(size=96), index=dates)
        first = next(cohort_records(returns, market, 60, "cap", "scaled", ("zero_contribution",)))
        market.iloc[60:] = np.nan
        returns.iloc[60:, 0] = np.nan
        second = next(cohort_records(returns, market, 60, "cap", "scaled", ("zero_contribution",)))
        for field in ("eligible_factors", "n_t", "pca_rank", "retained_pcs", "factor_exposures", "alpha_t"):
            self.assertEqual(first[field], second[field])
        self.assertEqual(len(second["missing_oos_factors_by_month"]), 36)

    def test_count_denominators_zero_pc_and_nonrandom_exclusions(self):
        rows = [
            {"formation": "1979-12", "eligible_factors": ["a", "b"], "n_t": 2, "retained_pcs": 1,
             "rank_limited": True, "fit_status": "fitted",
             "evaluations": {"complete_block": {"status": "scored", "sharpe": 4., "scored_months": 36}}},
            {"formation": "1980-01", "eligible_factors": ["a", "b"], "n_t": 0, "fit_status": "zero_pcs"},
            {"formation": "1980-02", "eligible_factors": ["a", "b", "c"], "n_t": 1, "retained_pcs": 1,
             "fit_status": "fitted", "evaluations": {"complete_block": {"status": "incomplete_oos_returns"}}},
        ]
        summary = summarize(rows, "complete_block")
        self.assertEqual(summary["mean_requested"], 1.0)
        self.assertAlmostEqual(summary["mean_requested_pct"], (100 + 100 / 3) / 3)
        self.assertEqual(summary["mean_retained_scored"], 1)
        self.assertEqual(summary["sharpe_zero_pc_as_zero"], 2.)
        self.assertEqual(summary["rank_limited"], 1)
        decades = list(decade_rows(rows, "complete_block"))
        self.assertEqual([d["inclusion_pct"] for d in decades], [100, 0])
        self.assertTrue(decades[1]["no_scored_cohorts"])
        self.assertEqual(exclusion_spans(rows, "complete_block"),
                         [{"first": "1980-01", "last": "1980-02", "count": 2}])

    def test_raw_projection_uses_full_covariance(self):
        sample = np.array([[1., 4.], [2., 6.], [3., 9.], [4., 11.], [6., 12.]])
        covariance = np.cov(sample, rowvar=False)
        direction = np.linalg.solve(covariance, sample.mean(axis=0))
        expected = direction / np.sqrt(direction @ covariance @ direction)
        np.testing.assert_allclose(full_covariance_weights(sample), expected)
