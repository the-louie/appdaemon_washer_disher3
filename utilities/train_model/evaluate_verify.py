# Copyright 2026 the_louie
# Evaluation-only script: load the trained model and verification features, predict, and print
# confusion matrix and classification report (TP/FP/FN distribution per label). No training.
# Inputs: saved model (models/dishwasher_rf_model.joblib), verification CSV (data/verify_features.csv).
# Verification features are from the first 15 minutes of each run; labels are from actual run end.
# Output: accuracy, confusion matrix, and classification report to stdout.

import warnings
from typing import Any, Tuple

try:
    import joblib
    import pandas as pd
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
except ImportError as e:
    raise SystemExit(
        f"Missing dependency: {e}. Install with: pip install -r utilities/train_model/requirements-dev.txt"
    ) from e

from config import MODEL_FILENAME, MODELS_DIRECTORY, VERIFY_FEATURES_CSV

# Must match train.py and Phase 1 output schema.
FEATURE_COLS = ["max_power", "mean_power", "std_power", "energy_sum"]
LABEL_COL = "label"
REQUIRED_COLS = FEATURE_COLS + [LABEL_COL]
# Fixed label order for confusion matrix and report; matches Phase 1 and inference config.
LABELS = ["fast", "deep_clean", "eco"]


def load_model_and_data() -> Tuple[Any, pd.DataFrame, pd.Series]:
    """Load the trained model and verification CSV; return (model, X, y_true). Raises on missing file or invalid data."""
    model_path = MODELS_DIRECTORY / MODEL_FILENAME
    if not model_path.is_file():
        raise FileNotFoundError(f"Model file not found: {model_path}")
    model = joblib.load(model_path)

    if not VERIFY_FEATURES_CSV.is_file():
        raise FileNotFoundError(f"Verification CSV not found: {VERIFY_FEATURES_CSV}")
    verify_df = pd.read_csv(VERIFY_FEATURES_CSV)

    if verify_df.empty:
        raise ValueError(f"Verification CSV is empty: {VERIFY_FEATURES_CSV}")

    missing = [c for c in REQUIRED_COLS if c not in verify_df.columns]
    if missing:
        raise ValueError(f"Verification CSV missing required columns: {missing}")

    if verify_df[REQUIRED_COLS].isna().any().any():
        raise ValueError("Verification CSV has NaNs in feature or label columns")

    y_true = verify_df[LABEL_COL]
    unexpected = set(y_true) - set(LABELS)
    if unexpected:
        raise ValueError(f"Verification CSV contains labels not in {LABELS}: {sorted(unexpected)}")

    X = verify_df[FEATURE_COLS].copy()
    return model, X, y_true


def run_evaluation(model: Any, X: pd.DataFrame, y_true: pd.Series) -> None:
    """Predict and print accuracy, confusion matrix, and classification report."""
    y_pred = model.predict(X)
    unexpected_pred = set(y_pred) - set(LABELS)
    if unexpected_pred:
        warnings.warn(
            f"Model predicted labels not in {LABELS}: {sorted(unexpected_pred)}; "
            "confusion matrix and report show only expected labels.",
            UserWarning,
            stacklevel=2,
        )
    accuracy = accuracy_score(y_true, y_pred)
    print(f"Verification accuracy: {accuracy:.2%}")
    cm = confusion_matrix(y_true, y_pred, labels=LABELS)
    cm_df = pd.DataFrame(cm, index=LABELS, columns=LABELS)
    print("Confusion matrix (rows=true, cols=predicted):")
    print(cm_df.to_string())
    print()
    print(classification_report(y_true, y_pred, labels=LABELS))


def main() -> None:
    model, X, y_true = load_model_and_data()
    run_evaluation(model, X, y_true)


if __name__ == "__main__":
    main()
