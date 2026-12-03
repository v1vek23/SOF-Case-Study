"""Load the fixed February 2022 size CMP inputs."""
import hashlib
from zipfile import ZipFile

import numpy as np
import pandas as pd

from src.download_public_data import verify
from src.validate_data import jkp_metadata


CMP_HASH = "67ab33370978fe7606a351a326fc02c77aec6e507fe0d06a6dfd04505c2cc606"
SEGMENTS = ("micro", "large")


def screen_rows(rows, directions):
    selected = rows.loc[
        rows["excntry"].eq("USA") & rows["size_grp"].isin(SEGMENTS)
        & rows["characteristic"].isin(directions)
        & np.isfinite(rows["ret_weighted"]) & np.isfinite(rows["signal_weighted"])
        & rows["signal_weighted"].ne(0) & rows["n_stocks"].ge(10)
    ].copy()
    selected["month"] = pd.to_datetime(selected["eom"]).dt.to_period("M").astype(str)
    selected["return_decimal"] = selected["ret_weighted"] * selected["characteristic"].map(directions)
    if selected.duplicated(["size_grp", "characteristic", "month"]).any():
        raise ValueError("Duplicate size-factor-month")
    return selected


def load_size_segments(raw):
    name = "JKP-replication.zip"
    path = raw / name
    verify(path, name)
    with ZipFile(path) as archive:
        metadata = jkp_metadata(archive)
        with archive.open("Data/cmp.csv") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != CMP_HASH:
                raise ValueError("CMP archive member checksum changed")
        with archive.open("Data/cmp.csv") as handle:
            source = pd.read_csv(handle)
    directions = {factor: entry["direction"] for factor, entry in metadata.items()}
    rows = screen_rows(source, directions)
    panels = {size: rows.loc[rows["size_grp"].eq(size)].pivot(
        index="month", columns="characteristic", values="return_decimal"
    ) for size in SEGMENTS}
    left, right = (panels[size] for size in SEGMENTS)
    ids = left.columns.intersection(right.columns)
    months = left.index.intersection(right.index)
    matched = int((left.loc[months, ids].notna() & right.loc[months, ids].notna()).sum().sum())
    if len(ids) != 153 or matched != 136237 or set(left.columns) != set(right.columns):
        raise ValueError(f"Unexpected matched size coverage: {len(ids)} IDs, {matched} matched observations")
    coverage = {"factor_ids": ids.tolist(), "matched_observations": matched,
                "first_month": months.min(), "last_month": months.max(),
                "rows_by_segment": rows.groupby("size_grp").size().to_dict(),
                "negative_signs": sum(value == -1 for value in directions.values())}
    return panels, coverage
