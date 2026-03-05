# Copyright 2026 the_louie
# Configuration for dishwasher log pipeline: single source of truth for paths and thresholds.

from pathlib import Path

_base = Path(__file__).resolve().parent
# Input: directory containing daily log files named disher-YYYYMMDD.log
DATA_DIRECTORY = (_base / ".." / ".." / "data").resolve()
# Output: directory where per-run Parquet files are written
OUTPUT_DIRECTORY = (_base / ".." / ".." / "processed_runs").resolve()

# Power above this (Watts) is considered "active"; below is standby. Keeps idle dips inside a run.
# Live app (dishwasher_monitor) must use the same values; see apps/dishwasher_program_monitor defaults.
STANDBY_THRESHOLD_WATTS = 5.0

# If power stays below standby for longer than this (minutes), the previous run is considered finished.
GAP_MINUTES = 15

# Device labels in log lines that denote the dishwasher (others, e.g. Tvättmaskinen, are ignored).
DISHWASHER_LABELS = frozenset({"Diskmaskinen", "disher"})

# Glob pattern for daily log files (relative to DATA_DIRECTORY)
LOG_FILE_PATTERN = "disher-*.log"
