# i1 PowerLogger

Copyright 2026 the_louie

AppDaemon app that logs power-sensor state changes to CSV files (one file per run) for later analysis (e.g. dishwasher pipeline). Listens to one entity; treats power above 1 W as "running" with 60-minute hysteresis; only records lines when the power change is greater than 1 W.

## App configuration (apps.yaml)

Example:

```yaml
disher:
  module: i1_powerlogger
  class: PowerLogger
  entity_id: sensor.diskmaskin_electric_consumption_w_2
  log_dir: /conf/logs
  # Optional:
  # threshold_watts: 1.0
  # below_threshold_minutes: 60
  # state_entity_id: sensor.diskmaskin_status
```

- **entity_id:** Home Assistant entity ID of the power sensor (required).
- **log_dir:** Directory for CSV log files. Default `logs` (relative to process cwd). Absolute path (e.g. `/conf/logs`) recommended for production. Must be a trusted path; the app does not resolve path traversal, so avoid values such as `../` outside the intended directory.
- **threshold_watts:** Power above this (W) is considered "running". Default 1.0.
- **below_threshold_minutes:** Minutes below threshold before a run is considered finished. Default 60.
- **state_entity_id:** Optional. Entity ID to read the machine's status string from when it lives on a different sensor. If not set, state is taken from the power entity via `get_state(..., attribute="all")`.

## Log format and filename

- **Filename:** `<sanitized_entity_id>_<run_start_timestamp>.csv` (e.g. `sensor_diskmaskin_electric_consumption_w_2_20260305_143022.csv`). Run start timestamp is timezone-aware, filesystem-safe (`YYYYMMDD_HHMMSS`).
- **Line format:** One line per relevant change: `timestamp;entity_id;state;old_power;new_power` (semicolon-separated, no header). Timestamp is timezone-aware ISO 8601. State is the sensor's state or a fallback (`unknown`/`unavailable`). Only lines where the power change is **> 1 W** (or `threshold_watts`) are written.

The state callback uses AppDaemon's `(entity, attribute, old, new, kwargs)` signature; `old` and `new` are string values. State for the log is obtained via `get_state(entity_id, attribute="all")` or from `state_entity_id` when configured.

## Run semantics

- **Running:** Power > threshold (default 1 W).
- **Run end:** Power has stayed below threshold for 60 minutes (or `below_threshold_minutes`).
- One CSV file per run; new file when a new run starts; no file handle kept open—each append uses a context manager and closes immediately.
- Non-numeric states (e.g. `unavailable`, `unknown`) are ignored with a logged warning; the app does not crash.

## Assumptions

- Single power sensor; configurable `entity_id` and `log_dir`. No dependency on the dishwasher monitor or inference pipeline.
