"""Integration checks against the downloaded, checksum-verified source vintages."""
from collections import Counter
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
from io import TextIOWrapper

from src.validate_data import PAPER_END, read_french, read_jkp, record, validate


RAW = Path("data/raw")


class SourceDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.prepared = Path(temporary.name)
        cls.report = validate(RAW, cls.prepared)

    def test_cz_ids_signs_weights_and_long_short_reconciliation(self):
        cz = self.report["cz"]
        self.assertEqual(Counter(entry["weighting"] for entry in cz["metadata"].values()), {"EW": 180, "VW": 26, "NA": 1})
        self.assertEqual({entry["direction"] for entry in cz["metadata"].values()}, {-1, 1})
        self.assertEqual(cz["source"]["series"], 207)
        self.assertEqual(cz["source"]["last"], "2021-12")
        self.assertEqual(cz["matched_long_spreads"], cz["source"]["observations"])

    def test_jkp_sign_applied_once_to_capped_weighted_returns(self):
        jkp, metadata, screened = read_jkp(RAW)
        self.assertEqual(len(metadata), 153)
        self.assertEqual(metadata["at_gr1"], {"direction": -1, "weighting": "vw_cap"})
        self.assertGreater(screened["below_five_stocks_per_leg"], 0)
        with ZipFile(RAW / "JKP-replication.zip") as archive:
            with archive.open("Data/hml.csv") as stream, TextIOWrapper(stream, newline="") as handle:
                actual = next(row for row in csv.DictReader(handle)
                              if row["excntry"] == "USA" and row["characteristic"] == "at_gr1"
                              and row["ret_vw_cap"] not in {"", "NA"} and int(row["n_stocks_min"]) >= 5)
        self.assertAlmostEqual(jkp["at_gr1"][actual["eom"][:7]], -float(actual["ret_vw_cap"]))

    def test_french_months_and_unit_conversion(self):
        market = read_french(RAW)
        self.assertEqual(market["Mkt-RF"]["1926-07"], 0.0296)
        self.assertEqual(market["RF"]["1926-07"], 0.0022)
        self.assertEqual(self.report["french"]["source"]["calendar_months_with_data"], 1153)
        self.assertEqual(self.report["french"]["source"]["interior_gaps"], 0)

    def test_prepared_rows_match_report_and_keep_existing_missing_values(self):
        for source in ("cz", "jkp", "french"):
            with self.subTest(source=source), (self.prepared / f"{source}.csv").open(newline="") as handle:
                rows = list(csv.DictReader(handle))
                self.assertTrue(all(row["month"] <= PAPER_END for row in rows))
                self.assertEqual(len({(row["factor"], row["month"]) for row in rows}), len(rows))
                expected = self.report[source]["through_2020"]
                self.assertEqual(sum(row["return_decimal"] == "" for row in rows), expected["blank_or_screened_rows"])
                self.assertEqual(sum(row["return_decimal"] != "" for row in rows), expected["observations"])

    def test_downloaded_panel_coverage(self):
        expected = {
            "cz": ("1926-01", "2020-12", 160749, 380, 75231),
            "jkp": ("1926-01", "2020-12", 137242, 18, 37178),
            "french": ("1926-07", "2020-12", 2268, 0, 0),
        }
        for source, dimensions in expected.items():
            with self.subTest(source=source):
                actual = self.report[source]["through_2020"]
                fields = ("first", "last", "observations", "interior_gaps", "missing_cells_on_common_span")
                self.assertEqual(tuple(actual[field] for field in fields), dimensions)

    def test_duplicate_record_is_rejected(self):
        market = read_french(RAW)
        with self.assertRaisesRegex(ValueError, "Duplicate factor-month"):
            record(market, "Mkt-RF", "1926-07", market["Mkt-RF"]["1926-07"])
