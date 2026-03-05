# Phase 3 inference

Copyright 2026 the_louie

Load the trained dishwasher classifier, extract the same four features from a live 15-minute buffer, and predict program and finish time. Used by the AppDaemon app and any script that consumes live power data.

## Feature contract

Feature names and order must match Phase 2 training exactly: `max_power`, `mean_power`, `std_power`, `energy_sum`. See `config.FEATURE_COLS`. The live buffer must provide `power_usage` (and optionally `timestamp`); `extract_live_features` computes the four statistics and returns a single-row DataFrame with fillna(0).

## Config

- `config.py`: `MODEL_PATH`, `FEATURE_COLS`, `PROGRAM_DURATION_MINUTES`, `DEFAULT_DURATION_MINUTES`. No hardcoded paths in production code; override via config or env if needed.
- Run the feature contract check: from project root, `python utilities/inference/test_feature_contract.py`.
