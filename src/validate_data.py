"""Validate the source files and export monthly decimal returns and coverage."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
from io import BytesIO, TextIOWrapper
import json
import math
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook

from src.download_public_data import SOURCES, verify


PAPER_END = "2020-12"
FRENCH_MEMBER = "Historical_Archives/08 2022 Update/ftp/F-F_Research_Data_Factors.CSV"


def month(label):
    return date.fromisoformat(label).isoformat()[:7]


def month_number(label):
    year, month_of_year = map(int, label.split("-"))
    return 12 * year + month_of_year - 1


def value(raw, divisor=1):
    if raw is None or raw.strip() in {"", "NA", "NaN"}:
        return None
    number = float(raw)
    if not math.isfinite(number):
        raise ValueError(f"Non-finite return {raw}")
    return number / divisor


def record(panel, factor, key, number):
    series = panel[factor]
    if key in series:
        raise ValueError(f"Duplicate factor-month: {factor}, {key}")
    series[key] = number


def read_cz(directory):
    panel = defaultdict(dict)
    with (directory / "SignalDoc.csv").open(encoding="utf-8-sig", newline="") as handle:
        metadata = {}
        for row in csv.DictReader(handle):
            if row["Cat.Signal"] == "Predictor":
                identifier = row["Acronym"]
                if identifier in metadata:
                    raise ValueError(f"Duplicate CZ metadata: {identifier}")
                metadata[identifier] = {"direction": int(row["Sign"]), "weighting": row["Stock Weight"]}
    with (directory / "PredictorLSretWide.csv").open(newline="") as handle:
        rows = csv.DictReader(handle)
        fields = rows.fieldnames
        if len(fields) != len(set(fields)) or set(fields) != {"date", *metadata}:
            raise ValueError("CZ wide header and metadata disagree")
        for row in rows:
            key = month(row["date"])
            for factor in metadata:
                # The provider applies the original-study sign in the wide file.
                record(panel, factor, key, value(row[factor], 100))
    if any(entry["direction"] not in {-1, 1} or entry["weighting"] not in {"EW", "VW", "NA"} for entry in metadata.values()):
        raise ValueError("Unexpected CZ sign or weighting metadata")
    if {factor for factor, details in metadata.items() if details["weighting"] == "NA"} != {"DivYieldST"}:
        raise ValueError("Unexpected CZ missing weighting metadata")
    return panel, metadata


def compare_cz_long(directory, panel):
    seen = set()
    matched = 0
    with (directory / "PredictorPortsFull.csv").open(newline="") as handle:
        for row in csv.DictReader(handle):
            if row["port"] != "LS":
                continue
            factor = row["signalname"]
            key = month(row["date"])
            number = value(row["ret"], 100)
            if factor not in panel or key not in panel[factor]:
                raise ValueError(f"Unexpected CZ long key: {factor}, {key}")
            wide = panel[factor][key]
            if (factor, key) in seen or (
                number != wide and (number is None or wide is None or
                                    not math.isclose(number, wide, rel_tol=1e-11, abs_tol=1e-14))
            ):
                raise ValueError(f"CZ long/wide mismatch: {factor}, {key}")
            seen.add((factor, key))
            if number is not None:
                matched += 1
    if matched != sum(number is not None for series in panel.values() for number in series.values()):
        raise ValueError("CZ long/wide nonmissing key sets disagree")
    return matched


def jkp_metadata(archive):
    workbook = load_workbook(BytesIO(archive.read("Factor Details.xlsx")), read_only=True, data_only=True)
    try:
        rows = workbook["details"].values
        columns = next(rows)
        identifier_index = columns.index("abr_jkp")
        direction_index = columns.index("direction")
        metadata = {}
        for row in rows:
            identifier = row[identifier_index]
            if identifier:
                direction = int(row[direction_index])
                if identifier in metadata or direction not in {-1, 1}:
                    raise ValueError(f"Invalid JKP direction mapping: {identifier}")
                metadata[identifier] = {"direction": direction, "weighting": "vw_cap"}
        return metadata
    finally:
        workbook.close()


def read_jkp(directory):
    panel = defaultdict(dict)
    counts = Counter()
    with ZipFile(directory / "JKP-replication.zip") as archive:
        metadata = jkp_metadata(archive)
        with archive.open("Data/hml.csv") as stream, TextIOWrapper(stream, newline="") as handle:
            for row in csv.DictReader(handle):
                factor = row["characteristic"]
                if row["excntry"] != "USA" or factor not in metadata:
                    continue
                key = month(row["eom"])
                number = value(row["ret_vw_cap"])
                if number is None:
                    counts["source_missing"] += 1
                elif int(row["n_stocks_min"] or "0") < 5:
                    counts["below_five_stocks_per_leg"] += 1
                    number = None
                else:
                    number *= metadata[factor]["direction"]
                record(panel, factor, key, number)
    return panel, metadata, counts


def read_french(directory):
    panel = defaultdict(dict)
    with ZipFile(directory / "F-F_Research_Data_Factors_CSV.zip") as archive:
        with archive.open(FRENCH_MEMBER) as stream, TextIOWrapper(stream, encoding="latin1", newline="") as handle:
            rows = csv.reader(handle)
            for row in rows:
                if row[:2] == ["", "Mkt-RF"]:
                    columns = row
                    break
            else:
                raise ValueError("French monthly header missing")
            for row in rows:
                if not row or len(row[0].strip()) != 6 or not row[0].strip().isdigit():
                    break
                label = row[0].strip()
                key = date(int(label[:4]), int(label[4:]), 1).isoformat()[:7]
                for factor in ("Mkt-RF", "RF"):
                    raw = row[columns.index(factor)].strip()
                    if raw in {"-99.99", "-999"}:
                        raise ValueError(f"French missing sentinel: {key}, {factor}")
                    record(panel, factor, key, value(raw, 100))
    return panel


def coverage(panel, end=None):
    by_factor = {}
    calendar = set()
    for factor, series in sorted(panel.items()):
        months = [key for key in series if (end is None or key <= end) and series[key] is not None]
        if not months:
            raise ValueError(f"No valid observations for {factor}")
        first, last = min(months), max(months)
        by_factor[factor] = {
            "first": first, "last": last, "observations": len(months),
            "interior_gaps": month_number(last) - month_number(first) + 1 - len(months),
            "blank_or_screened_rows": sum(number is None for key, number in series.items() if end is None or key <= end),
        }
        calendar.update(months)
    first, last = min(calendar), max(calendar)
    total = sum(stats["observations"] for stats in by_factor.values())
    return {
        "series": len(by_factor), "first": first, "last": last, "observations": total,
        "interior_gaps": sum(stats["interior_gaps"] for stats in by_factor.values()),
        "blank_or_screened_rows": sum(stats["blank_or_screened_rows"] for stats in by_factor.values()),
        "calendar_months_with_data": len(calendar),
        "missing_cells_on_common_span": (month_number(last) - month_number(first) + 1) * len(by_factor) - total,
        "by_factor": by_factor,
    }


def validate(raw_directory, output_directory):
    for name in SOURCES:
        verify(raw_directory / name, name)
    cz, cz_metadata = read_cz(raw_directory)
    matched = compare_cz_long(raw_directory, cz)
    jkp, jkp_ids, screened = read_jkp(raw_directory)
    french = read_french(raw_directory)
    if set(jkp) != set(jkp_ids) or len(jkp) != 153 or len(cz) != 207:
        raise ValueError("Factor identifiers/counts disagree with the paper universes")
    if any(details["observations"] < 60 for details in coverage(jkp, PAPER_END)["by_factor"].values()):
        raise ValueError("JKP series fell below the publication archive's 60-month coverage minimum")
    market = coverage(french)
    if market["interior_gaps"] or market["blank_or_screened_rows"] or market["last"] != "2022-07":
        raise ValueError("French July 2022 monthly coverage changed")
    output_directory.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, panel, metadata in (("cz", cz, cz_metadata), ("jkp", jkp, jkp_ids), ("french", french, {})):
        report[name] = {"source": coverage(panel), "through_2020": coverage(panel, PAPER_END), "metadata": metadata}
        with (output_directory / f"{name}.csv").open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(("month", "factor", "return_decimal"))
            for factor, series in sorted(panel.items()):
                for key, number in sorted(series.items()):
                    if key <= PAPER_END:
                        writer.writerow((key, factor, number))
    report["cz"]["matched_long_spreads"] = matched
    report["jkp"]["screened_rows"] = dict(screened)
    (output_directory / "coverage.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/prepared"))
    args = parser.parse_args()
    result = validate(args.raw_dir, args.output_dir)
    for source, details in result.items():
        for period in ("source", "through_2020"):
            dimensions = {key: val for key, val in details[period].items() if key != "by_factor"}
            print(source, period, dimensions)
