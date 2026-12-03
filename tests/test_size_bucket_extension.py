"""Checks for source parity, formation logic, paired inference and costs."""
from importlib import import_module
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

from src.size_segment_data import load_size_segments, screen_rows

extension = import_module("experiments.03_size_bucket_extension")


class SizeExtensionTests(unittest.TestCase):
    def test_pinned_archive_roster_overlap_and_sign(self):
        panels, coverage = load_size_segments(Path("data/raw"))
        self.assertEqual((len(coverage["factor_ids"]), coverage["matched_observations"]), (153, 136237))
        self.assertEqual((coverage["first_month"], coverage["last_month"]), ("1926-01", "2020-12"))
        self.assertEqual(coverage["negative_signs"], 73)
        self.assertEqual(list(panels["micro"].columns), list(panels["large"].columns))

    def test_archive_screen_and_one_sign_without_rescaling(self):
        rows = pd.DataFrame([
            ("USA", "micro", "at_gr1", "1963-01-31", 10, 1., -.025),
            ("USA", "large", "at_gr1", "1963-01-31", 9, 1., -.025),
            ("USA", "large", "at_gr1", "1963-02-28", 40, 0., .02),
            ("USA", "large", "at_gr1", "1963-03-31", 40, 1., np.nan),
            ("USA", "small", "at_gr1", "1963-01-31", 40, 1., .025),
        ], columns=["excntry", "size_grp", "characteristic", "eom", "n_stocks", "signal_weighted", "ret_weighted"])
        selected = screen_rows(rows, {"at_gr1": -1})
        self.assertEqual(selected["month"].tolist(), ["1963-01"])
        self.assertEqual(selected["return_decimal"].tolist(), [.025])

    def test_fixed_date_bounds_for_both_horizons(self):
        calendar = pd.period_range("1926-07", "2020-12", freq="M")
        dates = calendar.astype(str).to_numpy()
        for length in (120, 60):
            pairs = list(extension.formation_windows(dates, length))
            self.assertEqual(len(pairs), 661)
            self.assertEqual(dates[pairs[0][0]][-1], "1962-12")
            self.assertEqual(dates[pairs[-1][1]][-1], "2020-12")
            for train, test in pairs:
                self.assertEqual((len(dates[train]), len(dates[test])), (length, 36))
                self.assertEqual(calendar[train][-1] + 1, calendar[test][0])

    def test_joint_eligibility_and_frozen_fit_ignore_future_gaps_and_market(self):
        rng = np.random.default_rng(12)
        index = pd.period_range("1958-01", periods=96, freq="M").astype(str)
        panels = {s: pd.DataFrame(.1 + rng.normal(0, .04, (96, 3)), index=index, columns=list("abc"))
                  for s in extension.SEGMENTS}
        panels["large"].iloc[0, 2] = np.nan
        market = pd.Series(rng.normal(size=96), index=index)
        _, first = extension.assess(panels, market, 60, fixed=5)
        panels["micro"].iloc[60:, 0] = np.nan
        market.iloc[60:] = np.nan
        _, second = extension.assess(panels, market, 60, fixed=5)
        self.assertEqual(first[0]["joint_ids"], ["a", "b"])
        self.assertEqual(first[0]["joint_ids"], second[0]["joint_ids"])
        for size in extension.SEGMENTS:
            a, b = first[0][size], second[0][size]
            self.assertEqual(a["retained_pcs"], 2)
            np.testing.assert_allclose(a["factor_exposures"], b["factor_exposures"])
            train = panels[size].iloc[:60, :2].to_numpy()
            self.assertAlmostEqual((train @ np.array(a["factor_exposures"])).std(ddof=1), 1)
        self.assertEqual(second[0]["micro"]["held_missing_cells"], 36)

    def test_pairing_and_bootstrap_preserve_pair_positions(self):
        def r(micro, large):
            return {"micro": {"sharpe": micro}, "large": {"sharpe": large}}
        self.assertEqual(extension.pair_summary([r(3., 1.), r(100., None), r(4., 2.)])["difference"], 2.)
        large = np.arange(80, dtype=float)
        micro = large + 2
        micro[20:24] = np.nan
        result = extension.paired_bootstrap(micro, large, 36, draws=100)
        self.assertEqual(result["interval_95"], [2., 2.])
        self.assertEqual(result["draws"], 100)

    def test_idle_cash_sensitivity_does_not_fill_primary_path(self):
        dates = np.array(["1963-01", "1963-02", "1963-03"])
        vintage = {"oos_slice": slice(0, 1), **{
            s: {"fit_status": "fitted", "returns": np.array([2.]), "aligned_exposures": np.array([1.])}
            for s in extension.SEGMENTS
        }}
        output = extension.calendar_path([vintage], dates, 1)["micro"]
        self.assertIsNone(output["metrics_by_cost_bps"]["0"]["annual_mean"])
        self.assertEqual(output["idle_months"], ["1963-02", "1963-03"])
        self.assertAlmostEqual(output["idle_cash_sensitivity"]["0"]["annual_mean"], .08)

    def test_calendar_average_cost_and_annualization(self):
        def record(window, exposure, returns):
            return {"oos_slice": window, **{s: {"fit_status": "fitted", "returns": np.array(returns),
                                               "aligned_exposures": np.array([exposure])}
                                           for s in extension.SEGMENTS}}
        dates = np.array(["1963-01", "1963-02", "1963-03"])
        rows = [record(slice(0, 2), 2., [1., 2.]), record(slice(1, 3), 0., [4., 4.])]
        output = extension.calendar_path(rows, dates, 1)["micro"]
        calendar = output["calendar"]
        self.assertEqual([x["active"] for x in calendar], [1, 2, 1])
        np.testing.assert_allclose([x["return"] for x in calendar], [.01, .03, .04])
        np.testing.assert_allclose([x["turnover"] for x in calendar], [.02, .01, .01])
        gross = output["metrics_by_cost_bps"]["0"]
        self.assertAlmostEqual(gross["annual_mean"], 12 * np.mean([.01, .03, .04]))
        self.assertAlmostEqual(gross["annual_vol"], np.sqrt(12) * np.std([.01, .03, .04], ddof=1))
        cohort_mean = np.mean([np.sqrt(12) * np.mean(r) / np.std(r, ddof=1)
                               for r in ([.01, .02], [.04, .05])])
        self.assertNotAlmostEqual(gross["sharpe"], cohort_mean)
        self.assertAlmostEqual(gross["annual_mean"] - output["metrics_by_cost_bps"]["50"]["annual_mean"],
                               12 * .005 * np.mean([.02, .01, .01]))
        self.assertIsNone(extension.calendar_metrics(np.array([-1., .1]))["max_drawdown"])
