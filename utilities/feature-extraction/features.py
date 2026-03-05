# Copyright 2026 the_louie
# Extract four statistics from the first N minutes of a run (default 15). Timezone-naive timestamps assumed.

from typing import Optional

import pandas as pd

from load_label import COL_POWER, COL_TIMESTAMP


def extract_first_window_features(
    df: pd.DataFrame,
    label: str,
    source_file: Optional[str] = None,
    window_minutes: float = 15,
) -> Optional[dict]:
    """
    Slice to rows with timestamp <= start + window_minutes (start = min(timestamp)), then compute
    max, mean, std, sum of power_usage. Returns one row as dict: max_power, mean_power, std_power,
    energy_sum, label, source_file. Returns None if the slice is empty. Runs shorter than
    window_minutes use all available data. std may be NaN for single-row or constant power;
    callers should use fillna(0) before CSV export.
    Units: power_usage is in Watts; max_power, mean_power, std_power in W; energy_sum is sum of
    samples (same unit as input), not time-integrated energy.
    """
    if df is None or df.empty or COL_TIMESTAMP not in df.columns or COL_POWER not in df.columns:
        return None
    df = df.sort_values(COL_TIMESTAMP).reset_index(drop=True)
    start = df[COL_TIMESTAMP].min()
    cutoff = start + pd.Timedelta(minutes=window_minutes)
    slice_df = df.loc[df[COL_TIMESTAMP] <= cutoff]
    if slice_df.empty:
        return None
    power = slice_df[COL_POWER]
    max_power = power.max()
    mean_power = power.mean()
    std_power = power.std()
    energy_sum = power.sum()
    return {
        "max_power": float(max_power) if pd.notna(max_power) else None,
        "mean_power": float(mean_power) if pd.notna(mean_power) else None,
        "std_power": float(std_power) if pd.notna(std_power) else None,
        "energy_sum": float(energy_sum) if pd.notna(energy_sum) else None,
        "label": label,
        "source_file": source_file if source_file is not None else "",
    }
