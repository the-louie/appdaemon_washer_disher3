# Copyright 2026 the_louie
# Live buffer: first 15 minutes of a run as a DataFrame for feature extraction.

from typing import List, Tuple

import pandas as pd

# Column names matching offline pipeline (merge.py / export.py).
COL_TIMESTAMP = "timestamp"
COL_POWER = "power_usage"


def get_live_15_minute_buffer(
    samples: List[Tuple[pd.Timestamp, float]],
    run_start_time: pd.Timestamp,
    window_minutes: float = 15,
) -> pd.DataFrame:
    """
    From a list of (timestamp, power_usage) samples and run start time, return a DataFrame
    with timestamp and power_usage for the first window_minutes of the run (rows with
    timestamp <= run_start_time + window_minutes). Used by the live loop to feed extract_live_features.
    """
    if not samples:
        return pd.DataFrame(columns=[COL_TIMESTAMP, COL_POWER])

    cutoff = run_start_time + pd.Timedelta(minutes=window_minutes)
    rows = [(ts, p) for ts, p in samples if ts <= cutoff]
    if not rows:
        return pd.DataFrame(columns=[COL_TIMESTAMP, COL_POWER])

    df = pd.DataFrame(rows, columns=[COL_TIMESTAMP, COL_POWER])
    return df.sort_values(COL_TIMESTAMP).reset_index(drop=True)
