"""Regression tests for the Table 2 portfolio algorithm."""
from importlib import import_module
import unittest

import numpy as np
import pandas as pd

from src.capm_selection import alpha_t_statistics, eligibility, passing_alphas
from src.oos_evaluation import annualized_sharpe, evaluate_returns
from src.portfolio_optimization import tangency_weights
from src.rolling_pca import fit_correlation_pca


baseline = import_module("experiments.01_table2_baseline")


class Table2Tests(unittest.TestCase):
    def test_exact_calendar_windows(self):
        calendar = pd.period_range("1990-02", "2004-02", freq="M")
        for length in (60, 120):
            slices = list(baseline.windows(calendar, length))
            self.assertEqual(len(slices), len(calendar) - length - 36 + 1)
            for train, test in slices:
                self.assertEqual(len(calendar[train]), length)
                self.assertEqual(len(calendar[test]), 36)
                self.assertEqual(calendar[train][-1] + 1, calendar[test][0])
            self.assertEqual(calendar[slices[-1][1]][-1], calendar[-1])

    def test_oos_missingness_and_return_changes_leave_training_fit_unchanged(self):
        index = pd.period_range("2000-01", periods=96, freq="M").astype(str)
        rng = np.random.default_rng(17)
        returns = pd.DataFrame(0.04 + rng.normal(0, 0.03, (96, 3)), index=index,
                               columns=["a", "b", "c"])
        market = pd.Series(rng.normal(0, 0.03, 96), index=index)
        complete = next(baseline.cohort_audits(returns, market, 60))
        returns.iloc[60:, :] *= 2
        doubled = next(baseline.cohort_audits(returns, market, 60))
        returns.iloc[60, 0] = np.nan
        missing = next(baseline.cohort_audits(returns, market, 60))
        for key in ("eligible_factors", "n_t", "is_means", "is_sample_scales",
                    "standardized_loadings", "pc_weights", "factor_exposures"):
            self.assertEqual(complete[key], doubled[key])
            self.assertEqual(complete[key], missing[key])
        self.assertEqual(complete["status"], "scored")
        self.assertEqual(missing["status"], "incomplete_oos_returns")
        self.assertEqual(missing["missing_oos_factors_by_month"], {index[60]: ["a"]})
        self.assertIsNone(missing["oos_returns"][index[60]])
        self.assertEqual(doubled["oos_returns"][index[60]], 2 * complete["oos_returns"][index[60]])

    def test_complete_nonconstant_factors_only(self):
        returns = np.array([[1., 0.1, 5., 1.], [2., 0.1, np.nan, 2.], [3., 0.1, 6., np.inf]])
        complete, eligible = eligibility(returns)
        np.testing.assert_array_equal(complete, [True, True, False, False])
        np.testing.assert_array_equal(eligible, [True, False, False, False])

    def test_capm_ols_intercept_and_signed_threshold(self):
        market = np.array([-2., 0., 1., 4., 7.])
        returns = np.column_stack([5 + 2 * market + [-1., 1., .5, 0., -.5],
                                   -6 + market + [1., 0., -1., 0., .5]])
        design = np.column_stack([np.ones(len(market)), market])
        beta = np.linalg.lstsq(design, returns, rcond=None)[0]
        residual = returns - design @ beta
        variance = np.sum(residual**2, axis=0) / (len(market) - 2)
        expected = beta[0] / np.sqrt(np.linalg.inv(design.T @ design)[0, 0] * variance)
        np.testing.assert_allclose(alpha_t_statistics(returns, market), expected)
        np.testing.assert_array_equal(passing_alphas(np.array([-100., 2.99999, 3., 3.01])),
                                      [False, False, True, True])

    def test_pca_uses_all_eligible_factors_even_when_only_one_passes(self):
        rng = np.random.default_rng(404)
        market = rng.normal(size=60)
        training = rng.normal(0, 0.02, size=(60, 3))
        training -= training.mean(axis=0)
        training[:, 0] += 0.04
        audit = {}
        baseline.fit_cohort(training, market, np.array(["a", "b", "c"]), audit)
        self.assertEqual(audit["significant_factors"], ["a"])
        self.assertEqual(audit["eligible_factors"], ["a", "b", "c"])
        self.assertEqual(np.asarray(audit["standardized_loadings"]).shape, (3, 1))

    def test_correlation_scaling_and_projection_preserve_means(self):
        returns = np.array([[1., 120., 5.], [2., 90., 7.], [5., 180., 3.], [4., 200., 6.]])
        pca = fit_correlation_pca(returns)
        scaled = fit_correlation_pca(returns * [10., .01, 100.])
        np.testing.assert_allclose(pca.eigenvalues, scaled.eigenvalues)
        centered = ((returns - pca.means) / pca.scales) @ pca.loadings
        np.testing.assert_allclose(np.cov(centered, rowvar=False), np.diag(pca.eigenvalues), atol=1e-12)
        raw = returns @ pca.raw_loadings(3)
        np.testing.assert_allclose(raw, centered + pca.means @ pca.raw_loadings(3))
        self.assertGreater(np.linalg.norm(raw.mean(axis=0)), 0)

    def test_tangency_matches_analytic_solution_and_target_volatility(self):
        means = np.array([.01, -.02])
        variances = np.array([.09, .04])
        expected = np.linalg.solve(np.diag(variances), means)
        expected /= np.sqrt(expected @ np.diag(variances) @ expected)
        weights = tangency_weights(means, variances)
        np.testing.assert_allclose(weights, expected)
        self.assertAlmostEqual(weights @ np.diag(variances) @ weights, 1)
        self.assertGreater(weights @ means, 0)
        with self.assertRaisesRegex(ValueError, "invalid_pc_moments"):
            tangency_weights(means, np.array([.09, 0.]))

    def test_rank_failure_is_explicit(self):
        pattern = 0.05 + np.sin(np.arange(60)) * 0.01
        training = np.column_stack([pattern, pattern])
        with self.assertRaisesRegex(ValueError, "rank_below_requested_components"):
            baseline.fit_cohort(training, np.cos(np.arange(60)), np.array(["a", "b"]), {})

    def test_zero_pc_failure_is_explicit(self):
        training = -0.05 + 0.01 * np.sin(np.arange(60))[:, None]
        audit = {}
        with self.assertRaisesRegex(ValueError, "zero_pcs"):
            baseline.fit_cohort(training, np.cos(np.arange(60)), np.array(["negative"]), audit)
        self.assertEqual(audit["n_t"], 0)

    def test_three_summaries_use_the_same_scored_cohorts(self):
        rows = [
            {"formation": "2000-01", "status": "scored", "oos_sharpe": 1.0, "n_t": 1,
             "retained_pcs": 1, "eligible_factors": ["a", "b"], "absolute_count": 1, "strict_count": 1},
            {"formation": "2000-02", "status": "scored", "oos_sharpe": 3.0, "n_t": 2,
             "retained_pcs": 2, "eligible_factors": ["a", "b", "c", "d"], "absolute_count": 2, "strict_count": 2},
            {"formation": "2000-03", "status": "incomplete_oos_returns", "n_t": 4,
             "retained_pcs": 4, "eligible_factors": ["a", "b", "c", "d"], "strict_count": 4,
             "missing_oos_factors_by_month": {"2000-04": ["a"]}},
        ]
        result = baseline.summarize("jkp", 60, rows)
        self.assertEqual(result["reproduced_sharpe"], 2.0)
        self.assertEqual(result["reproduced_mean_pcs"], 1.5)
        self.assertEqual(result["reproduced_mean_pc_pct"], 50.0)
        self.assertEqual(result["mean_pcs_all_valid_fits"], 7 / 3)
        self.assertEqual(result["missing_oos_cohorts"], 1)

    def test_sharpe_sample_sd_annualization_and_missing_held_weights(self):
        self.assertAlmostEqual(annualized_sharpe(np.array([1., 2., 3.])), 2 * np.sqrt(12))
        with self.assertRaisesRegex(ValueError, "invalid_oos_volatility"):
            annualized_sharpe(np.ones(36))
        returns, held, missing = evaluate_returns(np.array([[1., np.nan], [np.nan, 3.]]),
                                                  np.array([2., 0.]))
        np.testing.assert_allclose(returns, [2., np.nan], equal_nan=True)
        np.testing.assert_array_equal(held, [0])
        np.testing.assert_array_equal(missing, [[False], [True]])
        with self.assertRaisesRegex(ValueError, "incomplete_oos_returns"):
            annualized_sharpe(returns)
