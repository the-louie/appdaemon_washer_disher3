# Copyright 2026 the_louie
# Slice master DataFrame by run boundaries and save each run to a Parquet file.

import logging
from pathlib import Path

import pandas as pd

LOG = logging.getLogger(__name__)

# Parquet schema: timestamp (datetime64[ns]), power_usage (float). No index column.


def save_runs_to_parquet(master_df, run_boundaries, output_dir):
    """
    For each run in run_boundaries, slice master_df from start to end (inclusive) and save as Parquet.
    Uses the full master_df so low-power dips within a run are included.
    Filename: dishwasher_run_0001.parquet, etc. (zero-padded run_id).
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if run_boundaries.empty:
        return

    for run_id, row in run_boundaries.iterrows():
        start_time = row["min"]
        end_time = row["max"]
        mask = (master_df["timestamp"] >= start_time) & (master_df["timestamp"] <= end_time)
        run_data = master_df.loc[mask].copy()
        # Keep only columns needed for downstream; drop optional state/device_label if present
        out_cols = [c for c in ["timestamp", "power_usage"] if c in run_data.columns]
        if not out_cols:
            LOG.warning("Run %s: no timestamp/power_usage columns; skipping.", run_id)
            continue
        run_data = run_data[out_cols]
        if run_data.empty:
            LOG.warning("Run %d has no rows in master_df; skipping.", run_id)
            continue

        filename = f"dishwasher_run_{int(run_id):04d}.parquet"
        filepath = output_path / filename
        run_data.to_parquet(filepath, index=False)
        LOG.info("Saved %s with %d rows.", filename, len(run_data))
