# Copyright 2026 the_louie
# Entrypoint: load config, merge logs, detect runs, export Parquet. No hardcoded paths or thresholds.

import argparse
import logging
import sys

logger = logging.getLogger(__name__)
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
    parser = argparse.ArgumentParser(description="Split dishwasher log files into per-run Parquet files.")
    parser.add_argument(
        "source",
        nargs="?",
        default=None,
        help="Directory containing disher-YYYYMMDD.log files (default: from config)",
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="Directory where per-run Parquet files are written (default: from config)",
    )
    args = parser.parse_args()
    source_dir = Path(args.source).resolve() if (args.source and str(args.source).strip()) else DATA_DIRECTORY
    target_dir = Path(args.target).resolve() if (args.target and str(args.target).strip()) else OUTPUT_DIRECTORY

    master_df = load_and_merge_data(source_dir)
    if master_df.empty:
        logger.warning("No dishwasher data found in %s", source_dir)
        return
    run_boundaries = extract_run_boundaries(
        master_df, standby_threshold=STANDBY_THRESHOLD_WATTS, gap_minutes=GAP_MINUTES
    )
    if run_boundaries.empty:
        logger.warning("No runs detected (threshold=%.1f W, gap=%d min).", STANDBY_THRESHOLD_WATTS, GAP_MINUTES)
        return
    save_runs_to_parquet(master_df, run_boundaries, target_dir)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    main()
