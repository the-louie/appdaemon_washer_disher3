# Code review: split-datafiles CLI parameters

**Date:** 2026-03-05 15:00  
**Scope:** New and modified code in `utilities/split-datafiles/main.py` (argparse source/target).

---

## 1. Common errors, problems, bad patterns

| # | Severity | Item | Location |
|---|----------|------|----------|
| 1 | Low | Empty string for source or target: `Path("").resolve()` yields cwd; script would use cwd instead of config. Treat empty or whitespace-only args as "use config". | main.py |

---

## 2. Bugs and logical errors

None beyond the empty-string case above.

---

## 3. Unwanted side effects

None. argparse and path resolution do not mutate global state.

---

## 4. Todo list for fixes

- [x] **1** Treat empty or whitespace-only source/target as "use config"; done (check args with strip() before resolve).

---

## 5. Summary

One low-severity fix: normalize source/target so that empty or blank arguments fall back to config defaults instead of resolving to the current working directory.

---

## 6. Second pass (final double-check)

Re-reviewed main.py after fix. No further issues. Lint clean. No unfixed items.
