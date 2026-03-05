# Copyright 2026 the_louie
# Detect run boundaries from continuous power series using standby and gap thresholds.

import pandas as pd


def extract_run_boundaries(master_df, standby_threshold, gap_minutes):
    """
    From a continuous time series (timestamp, power_usage), compute run boundaries.
    Rows with power_usage > standby_threshold are "active"; a gap longer than gap_minutes ends the run.

    Returns:
        DataFrame with index run_id (1-based) and columns 'min', 'max' (start/end timestamps).
    """
    if master_df.empty or "power_usage" not in master_df.columns or "timestamp" not in master_df.columns:
        return pd.DataFrame(columns=["min", "max"])

    active_df = master_df.loc[master_df["power_usage"] > standby_threshold].copy()
    if active_df.empty:
        return pd.DataFrame(columns=["min", "max"])

    active_df = active_df.sort_values("timestamp").reset_index(drop=True)
    active_df["time_diff"] = active_df["timestamp"].diff()
    # Elapsed time between rows; comparison is DST-safe (no wall-clock ambiguity).
    gap_timedelta = pd.Timedelta(minutes=gap_minutes)
    active_df["is_new_run"] = active_df["time_diff"] > gap_timedelta
    # First row starts run 1
    active_df.iloc[0, active_df.columns.get_loc("is_new_run")] = True
    active_df["run_id"] = active_df["is_new_run"].cumsum()

    run_boundaries = active_df.groupby("run_id")["timestamp"].agg(["min", "max"])
    return run_boundaries
