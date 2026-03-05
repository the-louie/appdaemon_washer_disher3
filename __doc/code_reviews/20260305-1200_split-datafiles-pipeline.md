# Code review: split-datafiles pipeline

**Date:** 2026-03-05 12:00  
**Scope:** All new and modified code in `utilities/split-datafiles/`

---

## 1. Common errors, problems, bad patterns

| # | Severity | Item | Location |
|---|----------|------|----------|
| 1 | Low | Config uses `os.path` while rest of codebase uses `pathlib.Path`; paths are not resolved to absolute, so when script is run from different cwd they may resolve differently. | config.py |
| 2 | Low | Bare `except Exception` in `date_from_name` swallows all errors; could hide bugs. Prefer narrowing or re-raising. | parser.py |
| 3 | Low | `_sanity_checks(master_df, data_directory)` accepts `data_directory` but never uses it; dead parameter. | merge.py |
| 4 | Low | `logging.basicConfig` inside `main()` is fine for a script but runs every time `main()` is called; if ever used as library, caller's logging setup could be overridden. | main.py |

---

## 2. Bugs and logical errors

| # | Severity | Item | Location |
|---|----------|------|----------|
| 5 | Medium | Empty `run_data` slice: if `master_df` has no rows in [start_time, end_time] (e.g. timezone or clock skew), we still write a Parquet file with 0 rows. Could add a guard to skip writing empty runs. | export.py |
| 6 | Low | `run_id` from `groupby().agg()` has integer index; `iterrows()` yields run_id as index. For single-run edge case this is correct; no bug found but worth noting. | export.py |

---

## 3. Unwanted side effects

| # | Severity | Item | Location |
|---|----------|------|----------|
| 7 | None | No mutation of input DataFrames beyond intended (merge updates dtypes in place on its own concat result; export uses `.copy()`). | — |
| 8 | Low | Config module is imported at load time; `DATA_DIRECTORY` etc. are computed once. If someone changed working directory after import, paths already computed would not change. Acceptable for script. | config.py |

---

## 4. Todo list for fixes

- [x] **1** Resolve config paths to absolute using `pathlib.Path(__file__).resolve().parent` and resolve(); done in config.py.
- [x] **2** In `date_from_name`, catch only `IndexError`, `AttributeError`; done in parser.py.
- [x] **3** Remove unused `data_directory` parameter from `_sanity_checks` and its call site; done in merge.py.
- [x] **4** Move `logging.basicConfig` to `if __name__ == "__main__":` block; done in main.py.
- [x] **5** In `save_runs_to_parquet`, skip writing when run slice is empty and log warning; done in export.py.

---

## 5. Summary

No critical bugs. A few low/medium issues: path resolution for robustness, narrowing exception handling, removing dead parameter, optional skip of empty run files, and optional logging placement. Addressing 1–3 and 5 is recommended; 4 is optional.

---

## 6. Second pass (after fixes)

- All five fixes applied. Re-read of `config.py`, `parser.py`, `merge.py`, `export.py`, `main.py`: no new bugs introduced.
- `DATA_DIRECTORY` and `OUTPUT_DIRECTORY` are now `pathlib.Path` (resolved); `merge` and `export` accept Path or str via `Path(...)`. Lint clean.
- No further issues found.
