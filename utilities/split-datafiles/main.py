# Copyright 2026 the_louie
# Entrypoint: load config, merge logs, detect runs, export Parquet. No hardcoded paths or thresholds.

import logging
import sys
from pathlib import Path

# Ensure script directory is on path when run from project root
_script_dir = Path(__file__).resolve().parent
if str(_script_dir) not in sys.path:
    sys.path.insert(0, str(_script_dir))

from config import (
    DATA_DIRECTORY,
    GAP_MINUTES,
    OUTPUT_DIRECTORY,
    STANDBY_THRESHOLD_WATTS,
)
from export import save_runs_to_parquet
from merge import load_and_merge_data
from run_detection import extract_run_boundaries


def main():
    master_df = load_and_merge_data(DATA_DIRECTORY)
    if master_df.empty:
        logging.warning("No dishwasher data found in %s", DATA_DIRECTORY)
        return
    run_boundaries = extract_run_boundaries(
        master_df, standby_threshold=STANDBY_THRESHOLD_WATTS, gap_minutes=GAP_MINUTES
    )
    if run_boundaries.empty:
        logging.warning("No runs detected (threshold=%.1f W, gap=%d min).", STANDBY_THRESHOLD_WATTS, GAP_MINUTES)
        return
    save_runs_to_parquet(master_df, run_boundaries, OUTPUT_DIRECTORY)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    main()
