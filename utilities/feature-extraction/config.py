# Copyright 2026 the_louie
# Single source of truth for feature-extraction paths and duration thresholds.
# Data origin: Parquet files from data/train and data/verify (output of split_train_verify.sh).
# Feature CSVs are derived data; no secrets or credentials in code or config.

from pathlib import Path

_base = Path(__file__).resolve().parent
_project_root = (_base / ".." / "..").resolve()

# Input directories: per-run Parquet files (schema: timestamp, power_usage).
TRAIN_DIR = _project_root / "data" / "train"
VERIFY_DIR = _project_root / "data" / "verify"

# Output CSV paths (one row per run: label + four features + optional source_file).
TRAIN_FEATURES_CSV = _project_root / "data" / "train_features.csv"
VERIFY_FEATURES_CSV = _project_root / "data" / "verify_features.csv"

# Duration boundaries (minutes). Label assignment:
#   fast:       duration < FAST_MAX_MINS
#   deep_clean: FAST_MAX_MINS <= duration <= DEEP_CLEAN_MAX_MINS
#   eco:        duration > DEEP_CLEAN_MAX_MINS
FAST_MAX_MINS = 150
DEEP_CLEAN_MAX_MINS = 240

# First N minutes of each run used for feature extraction.
WINDOW_MINUTES = 15
