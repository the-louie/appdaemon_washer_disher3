# E2E: MLOps and observability

Copyright 2026 the_louie

## 4.1 Prediction log

- **Location:** Configurable via AppDaemon app arg `prediction_log_path` (e.g. `data/prediction_log.csv`). If unset, prediction logging is disabled.
- **Format:** CSV with columns: run_start_time, predicted_label, duration_minutes, predicted_finish_time, max_power, mean_power, std_power, energy_sum. One row per successful prediction. Header written when the file is created.
- **Permissions:** Operator should set file and directory permissions so only the AppDaemon process (and intended readers) can read/write; avoid world-writable.

## 4.2 Actual end time

- **Semantics:** A run is considered finished when power has stayed below the standby threshold for at least `gap_minutes` (same as `run_detection.py`). The actual end time logged is the time of the first sample below threshold that started that gap (conservative approximation to run end).
- **Location:** Configurable via app arg `actual_end_log_path`. If unset, actual-end logging is disabled.
- **Format:** CSV with columns: run_start_time, actual_end_time. Enables joining with prediction log by run_start_time to compare predicted vs actual finish.

## 4.3 Failure alerting

- **Prediction failure:** If an exception occurs during prediction (e.g. feature extraction or model predict), the app logs at ERROR and, if `notify_service` is set, sends a notification with the failure message so the operator is aware.
- **Script/process crash:** AppDaemon runs as a long-lived process. For process exit or host failure, use external monitoring (e.g. HA automation on AppDaemon state, or a watchdog) and document trigger conditions and who is notified.
- **Connection drop:** If the ingestion path uses Cloudflare or an external endpoint, connection drops are outside this app (sensor state becomes unavailable). Document in ops how to detect and alert on prolonged "unavailable" sensor state (e.g. HA template or automation).
