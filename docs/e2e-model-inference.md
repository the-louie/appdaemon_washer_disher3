# E2E: Model and inference logic

Copyright 2026 the_louie

## 3.1 Feature set and program durations

- **Canonical feature set:** The four columns used for training and live inference are `max_power`, `mean_power`, `std_power`, `energy_sum`. Column names and order are defined in `utilities/inference/config.py` as `FEATURE_COLS`. Training (`utilities/train_model/train.py`) uses the same list; `train_features.csv` and live feature extraction must match this order.
- **Training output:** Phase 2 writes `train_features.csv` (and optionally verify) and the model to `models/dishwasher_rf_model.joblib`. Feature extraction (Phase 1 batch and live) produces DataFrames with exactly `FEATURE_COLS`.
- **Program labels and duration:** Labels are `fast`, `deep_clean`, `eco`. Duration (minutes) per program and default fallback are in `utilities/inference/config.py` (`PROGRAM_DURATION_MINUTES`, `DEFAULT_DURATION_MINUTES`). Unknown labels use the default duration and are logged; see `utilities/inference/predict.py`.

## 3.2 Finish time and timezone

- **Computation:** Estimated finish time = run start time + duration (minutes). Run start comes from the live app (`pd.Timestamp.now()`).
- **Timezone:** Timestamps are timezone-naive and follow system local time. The inference module does not convert to UTC; finish time is intended for local display and notifications.
- **Output format:** When logged or sent to notify, the finish time is rendered as a string (e.g. pandas default ISO-like format). For dashboards or APIs, format explicitly (e.g. `ts.strftime("%Y-%m-%d %H:%M")`) if a specific human-readable format is required.
