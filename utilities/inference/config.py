# Copyright 2026 the_louie
# Single source of truth for Phase 3 inference: model path and feature contract.
# Model artifact is produced by Phase 2 (utilities/train_model).

from pathlib import Path

_base = Path(__file__).resolve().parent
_project_root = (_base / ".." / "..").resolve()

# Model path: must match Phase 2 output. Configurable via this module; no hardcoded path in production code.
MODEL_PATH = _project_root / "models" / "dishwasher_rf_model.joblib"

# Feature names and order must match Phase 2 training exactly (max_power, mean_power, std_power, energy_sum).
FEATURE_COLS = ["max_power", "mean_power", "std_power", "energy_sum"]

# Average duration per program (minutes). Keys must match model label set (fast, deep_clean, eco). Used for finish-time prediction.
PROGRAM_DURATION_MINUTES = {"fast": 60, "deep_clean": 180, "eco": 250}
# Fallback when model returns an unknown label; log when used.
DEFAULT_DURATION_MINUTES = 120
