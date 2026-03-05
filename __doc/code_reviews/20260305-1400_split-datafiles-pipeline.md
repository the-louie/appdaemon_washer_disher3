# Code review: split-datafiles pipeline (iteration)

**Date:** 2026-03-05 14:00  
**Scope:** All code in `utilities/split-datafiles/`

---

## 1. Common errors, problems, bad patterns

| # | Severity | Item | Location |
|---|----------|------|----------|
| 1 | Low | run_detection assumes `master_df` has a "timestamp" column; only "power_usage" is checked. If "timestamp" is missing, KeyError occurs later. | run_detection.py |
| 2 | Low | export: if both "timestamp" and "power_usage" are missing from run_data, out_cols is empty and run_data[out_cols] yields a DataFrame with rows but no columns; we still write Parquet. Guard recommended. | export.py |

---

## 2. Bugs and logical errors

No additional bugs identified beyond the defensive gaps above.

---

## 3. Unwanted side effects

None. Merge mutates only its own concat result; export uses .copy(); parser does not modify inputs.

---

## 4. Todo list for fixes

- [x] **1** run_detection: return early with empty boundaries if "timestamp" not in master_df.columns; done.
- [x] **2** export: skip writing (and log warning) when out_cols is empty; done (existing empty run_data check unchanged).

---

## 5. Summary

Two low-severity defensive improvements: validate required columns in run_detection and avoid writing Parquet when no output columns or no rows.

---

## 6. Second pass (final double-check)

Re-reviewed all modules after applying fixes. No further issues. Lint clean. No unfixed items; __doc/TODO.md not updated.
