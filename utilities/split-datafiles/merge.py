# Copyright 2026 the_louie
# Load and merge daily log DataFrames into one continuous time series.

import logging
from pathlib import Path

import pandas as pd

from config import DATA_DIRECTORY, LOG_FILE_PATTERN
from parser import list_log_files, parse_log_file

LOG = logging.getLogger(__name__)


def load_and_merge_data(data_directory=None):
    """
    Load all daily log files from data_directory, parse dishwasher lines, concatenate and sort by timestamp.

    Returns:
        DataFrame with columns timestamp (datetime64[ns]), power_usage (float). Optional columns state, device_label
        are kept for debugging but can be dropped before Parquet. Timezone-naive, sortable.
    """
    if data_directory is None:
        data_directory = DATA_DIRECTORY
    data_directory = Path(data_directory)
    files = list_log_files(data_directory, pattern=LOG_FILE_PATTERN)
    if not files:
        return pd.DataFrame(columns=["timestamp", "power_usage"])

    df_list = []
    for f in files:
        df = parse_log_file(f)
        if df.empty:
            continue
        df_list.append(df)

    if not df_list:
        return pd.DataFrame(columns=["timestamp", "power_usage"])

    master_df = pd.concat(df_list, ignore_index=True)
    master_df = master_df.sort_values(by="timestamp").reset_index(drop=True)

    # Ensure dtypes; treat missing power as zero so run_detection and features do not see NaN.
    master_df["timestamp"] = pd.to_datetime(master_df["timestamp"])
    master_df["power_usage"] = pd.to_numeric(master_df["power_usage"], errors="coerce").astype("float64")
    master_df["power_usage"] = master_df["power_usage"].fillna(0.0)

    _sanity_checks(master_df, files)
    return master_df


def _sanity_checks(master_df, file_list=None):
    """Optional checks: duplicate timestamps, all-null columns, timestamp range vs file set. Log or raise; do not modify data."""
    if master_df.empty:
        return
    if master_df["timestamp"].isna().any():
        LOG.warning("Some timestamps are null")
    if master_df["power_usage"].isna().any():
        LOG.warning("Some power_usage values are null")
    dup = master_df["timestamp"].duplicated()
    if dup.any():
        LOG.warning("Duplicate timestamps: %d rows", dup.sum())

    if file_list and not master_df["timestamp"].isna().all():
        try:
            dates = []
            for p in file_list:
                stem = getattr(p, "stem", None) or str(p)
                part = stem.split("-", 1)[-1] if "-" in stem else ""
                if len(part) == 8 and part.isdigit():
                    dates.append(part)
            if dates:
                dates.sort()
                min_date_str, max_date_str = dates[0], dates[-1]
                min_ts = pd.to_datetime(min_date_str, format="%Y%m%d")
                max_ts = pd.to_datetime(max_date_str, format="%Y%m%d") + pd.Timedelta(days=1)
                ts_min = master_df["timestamp"].min()
                ts_max = master_df["timestamp"].max()
                if ts_min < min_ts or ts_max > max_ts:
                    LOG.warning(
                        "Merged timestamp range [%s, %s] outside file set dates [%s, %s]",
                        ts_min, ts_max, min_date_str, max_date_str,
                    )
        except (ValueError, TypeError, IndexError):
            pass
