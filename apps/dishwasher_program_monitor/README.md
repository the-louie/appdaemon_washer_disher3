# Dishwasher program monitor (Phase 3 live inference)

Copyright 2026 the_louie

AppDaemon app that uses live power data to detect run start, buffer the first 15 minutes, predict program and finish time, and optionally notify. Assumes one dishwasher and one power/energy source.

## Status

The app works, but it is not useful yet:

- **The model knows one program.** All 137 runs it was trained on are labelled `fast`, so it always answers `fast`. It needs runs labelled with the program that was chosen.
- **It can't run in the usual AppDaemon container.** That is Alpine Linux, and scikit-learn has no ready-made package for it (1.10.0, December 2026). The model file needs scikit-learn 1.7.2.

## Prerequisites

- Security: mTLS and Alpine gateway must be in place before enabling the live stream (see `docs/phase3-live-inference-security.md`).
- Model: Phase 2 must have produced `models/dishwasher_rf_model.joblib`; path is configurable via `utilities/inference/config.py`.
- AppDaemon must have the project root on the Python path so `utilities.inference` can be imported.

## App configuration (apps.yaml)

Example:

```yaml
dishwasher_program_monitor:
  module: dishwasher_monitor
  class: DishwasherMonitor
  power_entity: sensor.dishwasher_power
  notify_service: notify.mobile_app_phone
  standby_threshold_watts: 5.0
  gap_minutes: 15
```

- **power_entity:** Home Assistant entity ID of the dishwasher power sensor (required).
- **notification_channel:** Optional, default `appliance_alerts`. The Android channel the messages arrive on.
- **notify_service:** Optional. Service name for notifications (e.g. `notify.mobile_app_phone`). If set, the app calls it with a message containing predicted program and estimated finish time.
- **standby_threshold_watts:** Power above this (W) is considered "run active". Default 5.0, aligned with offline pipeline.
- **gap_minutes:** Minutes below threshold before a run is considered finished. Default 15.

## Integration and output

- **Run start:** Detected when power rises above `standby_threshold_watts`.
- **Buffer:** First 15 minutes of samples (timestamp, power_usage) from run start; then feature extraction and prediction run once per run.
- **Output:** Logs "Predicted program: <label>; estimated finish: <timestamp>." If `notify_service` is set, sends one notification per run with the same information, unless `irisone` says that the phone's owner is away. No sensitive data in logs.

## Assumptions

- Single dishwasher, one power sensor.
- Live data reaches the inference service over a secured channel (mTLS) after gateway.

## Operational

- For the first few live runs, monitor logs to ensure the 15-minute buffer is correct and there are no timezone or boundary errors (see Phase E checklist).
