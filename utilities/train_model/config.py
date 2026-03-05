# Copyright 2026 the_louie
# Single source of truth for Phase 2 training: paths to feature CSVs and model output.
# Input CSVs are produced by Phase 1 (utilities/feature-extraction); model is consumed by Phase 3.

from pathlib import Path

_base = Path(__file__).resolve().parent
_project_root = (_base / ".." / "..").resolve()

# Feature CSVs (same paths as Phase 1 output).
TRAIN_FEATURES_CSV = _project_root / "data" / "train_features.csv"
VERIFY_FEATURES_CSV = _project_root / "data" / "verify_features.csv"

# Model output: directory and filename. Overwriting is intentional; pipeline writes before Phase 3 deploy.
MODELS_DIRECTORY = _project_root / "models"
MODEL_FILENAME = "dishwasher_rf_model.joblib"
