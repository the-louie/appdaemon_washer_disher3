# Code review: E2E verification and DevSecOps (new and modified code)

**Date:** 2026-03-05 17:00  
**Scope:** Code touched by E2E plan: `apps/dishwasher_program_monitor/dishwasher_monitor.py`, `utilities/split-datafiles/merge.py`, `utilities/split-datafiles/run_detection.py`, `utilities/inference/predict.py`.

---

## 1. Common errors, problems, bad patterns

| # | Severity | Item | Location |
|---|----------|------|----------|
| 1 | Low | Empty string for `prediction_log_path` or `actual_end_log_path`: `Path("")` yields current directory; app would write logs under cwd. Treat empty or whitespace-only as disabled. | dishwasher_monitor.py |
| 2 | Low | Redundant NaN check: after `fillna(0.0)` in merge, `power_usage` has no NaNs; `_sanity_checks` still warns on null power. Harmless; keeps defense if fillna is ever removed. | merge.py |

---

## 2. Bugs and logical errors

| # | Severity | Item | Location |
|---|----------|------|----------|
| 3 | **High** | When power is above threshold but run start not yet confirmed (hysteresis: `_run_start_time` is None), we still enter `if not self._predicted_this_run` and compute `window_end = self._run_start_time + pd.Timedelta(minutes=15)`, causing `TypeError: unsupported operand type(s) for +: 'NoneType' and 'Timedelta'`. Must only use `_run_start_time` for window_end when it is not None. | dishwasher_monitor.py L101–105 |

---

## 3. Unwanted side effects

| # | Severity | Item | Location |
|---|----------|------|----------|
| 4 | None | Log and notify are best-effort; OSError on file write is caught and logged; no logic depends on log success. | dishwasher_monitor.py |

---

## 4. Todo list for fixes

- [x] **3** Guard: only compute `window_end` and call `_run_prediction()` when `self._run_start_time is not None`; done.
- [x] **1** Treat empty or whitespace-only `prediction_log_path` and `actual_end_log_path` as disabled (skip file logging); done.

---

## 5. Summary

One high-severity bug (use of `_run_start_time` when it can be None) and one low-severity hardening (empty log path). Item 2 is informational; no change required. All fixes implemented.

## 6. Second pass (final double-check)

Re-reviewed `dishwasher_monitor.py` after fixes. Guard on L103 ensures `_run_start_time` is not None before computing `window_end`. Log paths normalized so empty/whitespace is disabled. No further issues. No unfixed items; nothing copied to __doc/TODO.md.
