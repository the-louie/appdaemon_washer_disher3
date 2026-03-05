# E2E: Data pipeline and edge cases

Copyright 2026 the_louie

## 2.1 Timestamp and gap usage

- **merge.py:** Timezone-naive `pd.to_datetime`; power_usage coerced to float (NaN for invalid). Sorted by timestamp.
- **parser.py:** Naive parse of log timestamps (no timezone).
- **run_detection.py:** `GAP_MINUTES` and `pd.Timedelta(minutes=gap_minutes)`; a run ends when time_diff between consecutive active rows exceeds that timedelta. The 15-minute gap is **elapsed wall-clock time** between active samples.
- **Live app:** Uses `pd.Timestamp.now()` (local, timezone-naive) and `pd.Timedelta(minutes=15)` for the buffer window and for gap-after-below-threshold. Same semantics: 15 minutes of elapsed time.
- **DST:** Timestamps are timezone-naive (local). Pandas timedelta arithmetic uses elapsed time; a DST transition (e.g. clock moves forward one hour) does not change the meaning of "15 minutes elapsed." Gap and buffer logic are DST-safe because we compare time deltas, not wall-clock hour. Document in deployment: if logs or live data are stored in UTC, convert to a consistent zone (or keep UTC) and use the same zone for run boundaries and buffer so gap calculation remains correct.
- **Live ingestion contract:** Sampling interval and null/missing behaviour are app-dependent (e.g. HA sensor updates). Define: missing values are treated as zero power (or forward-filled) before run detection and feature extraction; document max acceptable gap (e.g. few minutes) for "network drop" in ops.

## 2.2 Missing readings and standby behaviour

- **Missing readings:** In the offline pipeline, `merge.py` fills `power_usage` NaN (from parse/coerce) with 0 before run detection and feature extraction so no crash and defined semantics (missing = zero power). Live feature extraction uses `fillna(0)` in `extract_live_features`.
- **Standby hysteresis:** To avoid multiple false run starts from brief power fluctuations above/below threshold, the live monitor uses a **minimum active duration** (configurable, default 1 minute): run start is recorded only after power has stayed above threshold for at least that long. Below-threshold gap (GAP_MINUTES) still defines run end. Offline run_detection naturally merges short dips within a run because a new run only starts after a gap > GAP_MINUTES between active rows.
