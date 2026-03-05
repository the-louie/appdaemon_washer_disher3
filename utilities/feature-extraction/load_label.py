# Copyright 2026 the_louie
# Load single-run Parquet and assign label from total duration (configurable thresholds).

from pathlib import Path
from typing import Optional, Tuple, Union

import pandas as pd

# Expected Parquet columns (see utilities/split-datafiles README).
COL_TIMESTAMP = "timestamp"
COL_POWER = "power_usage"


def load_parquet(path: Union[Path, str]) -> pd.DataFrame:
    """
    Load one Parquet file. Returns DataFrame with timestamp and power_usage, or empty DataFrame on error.
    Does not abort the batch; callers should skip empty results.
    """
    path = Path(path)
    try:
        df = pd.read_parquet(path)
        if df is None or df.empty:
            return pd.DataFrame()
        # Normalize column names if needed; expect timestamp, power_usage
        if COL_TIMESTAMP not in df.columns or COL_POWER not in df.columns:
            return pd.DataFrame()
        return df[[COL_TIMESTAMP, COL_POWER]].copy()
    except Exception:
        return pd.DataFrame()


def duration_and_label(
    df: pd.DataFrame,
    fast_max_mins: float,
    deep_clean_max_mins: float,
) -> Optional[Tuple[float, str]]:
    """
    Compute run duration (minutes) and label from full-run timestamps.
    Uses configurable thresholds: fast < fast_max_mins, deep_clean in [fast_max_mins, deep_clean_max_mins], eco > deep_clean_max_mins.
    Boundaries are inclusive for deep_clean (e.g. 150 min -> deep_clean).
    Returns (duration_mins, label) or None if df is empty. Single-row run yields duration 0 and is labeled by that value.
    """
    if df is None or df.empty:
        return None
    df = df.copy()
    if COL_TIMESTAMP not in df.columns:
        return None
    # Ensure datetime and sort so min/max are correct
    ts = pd.to_datetime(df[COL_TIMESTAMP], errors="coerce")
    if ts.isna().all():
        return None
    df = df.loc[ts.notna()].copy()
    df[COL_TIMESTAMP] = pd.to_datetime(df[COL_TIMESTAMP])
    df = df.sort_values(COL_TIMESTAMP).reset_index(drop=True)
    t_min = df[COL_TIMESTAMP].min()
    t_max = df[COL_TIMESTAMP].max()
    duration_mins = (t_max - t_min).total_seconds() / 60.0

    if duration_mins < fast_max_mins:
        label = "fast"
    elif duration_mins <= deep_clean_max_mins:
        label = "deep_clean"
    else:
        label = "eco"
    return (duration_mins, label)
