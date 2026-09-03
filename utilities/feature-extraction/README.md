# Feature extraction — Phase 1

Loads per-run Parquet files from `data/train` and `data/verify`, assigns a label from total run duration (fast / deep_clean / eco), extracts four statistics from the first 15 minutes of each run, and writes `train_features.csv` and `verify_features.csv`.

## Layout

- **Input:** Parquet files in `data/train` and `data/verify` (from `utilities/split-datafiles/split_train_verify.sh`). Schema: `timestamp`, `power_usage` (see split-datafiles README).
- **Output:** `data/train_features.csv` and `data/verify_features.csv` with columns: max_power, mean_power, std_power, energy_sum, label, source_file. The `source_file` column records the Parquet filename for each row (audit and debugging).
- **Config:** Paths and duration thresholds are in `config.py`; all paths are relative to the project root. Set `TRAIN_DIR`, `VERIFY_DIR`, `TRAIN_FEATURES_CSV`, `VERIFY_FEATURES_CSV`, `FAST_MAX_MINS`, `DEEP_CLEAN_MAX_MINS`, and `WINDOW_MINUTES` there.

## Dependencies

- `pandas` (2.0+)
- `pyarrow` (14.0+)

See `requirements-dev.txt`. No scikit-learn or joblib in Phase 1.

## Running

From project root: `python utilities/feature-extraction/main.py`. Paths in `config.py` resolve from the config file location to the project root.

**Security note:** Data origin is local Parquet files; feature CSVs are derived data. mTLS and secure data flow are out of scope for Phase 1 and must be addressed if the pipeline is extended for live inference or network endpoints.
