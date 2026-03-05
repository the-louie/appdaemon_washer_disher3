# Phase 1 feature extraction — completion summary

Implemented the full Phase 1 pipeline for dishwasher program detection: load Parquet runs from `data/train` and `data/verify`, assign labels from total run duration (fast / deep_clean / eco), extract four statistical features from the first 15 minutes of each run, and export `train_features.csv` and `verify_features.csv`.

**Layout:** New package `utilities/feature-extraction/` with `config.py` (single source of truth for paths and duration thresholds), `load_label.py` (Parquet load and duration-based labeling), `features.py` (first-N-minute window statistics), `batch.py` (directory glob and CSV write), and `main.py` (entry point). Dependencies: pandas and pyarrow only, aligned with `utilities/split-datafiles/requirements.txt`.

**Duration boundaries:** fast &lt; 150 min, deep_clean 150–240 min (inclusive), eco &gt; 240 min. All thresholds and paths come from config; no magic numbers in core logic.

**Features:** For each run, the first 15 minutes (from min(timestamp)) are used to compute max_power, mean_power, std_power, energy_sum. Runs shorter than 15 minutes use all available data. std is filled with 0 when NaN (single-row or constant power). Label is computed from the full run duration, not the window.

**Batch and export:** Glob `*.parquet` in the given directory (no recursive). Each file yields at most one row. CSV written with index=False and stable column order: max_power, mean_power, std_power, energy_sum, label, source_file. source_file retained for audit.

**Edge cases:** Empty or corrupt Parquet returns empty DataFrame and is skipped. Empty directory produces an empty CSV with correct headers. Single-row runs (duration 0) are labeled as fast. Timestamps are normalized to datetime and sorted before duration and window slice.

**Documentation:** README describes layout, inputs, outputs, and config. Security note added: data origin and derived nature of CSVs; mTLS/secure data flow out of scope for Phase 1. No terminal commands were run per plan rules.
