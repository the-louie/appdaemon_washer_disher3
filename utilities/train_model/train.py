# Copyright 2026 the_louie
# Phase 2: Load feature CSVs, train Random Forest, evaluate on verification set, save model to disk.
# Consumes train_features.csv and verify_features.csv from Phase 1; outputs dishwasher_rf_model.joblib for Phase 3.

from pathlib import Path
from typing import Tuple

try:
    import joblib
    import pandas as pd
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score, classification_report
except ImportError as e:
    raise SystemExit(
        f"Missing dependency: {e}. Install with: pip install -r utilities/train_model/requirements-dev.txt"
    ) from e

from config import MODEL_FILENAME, MODELS_DIRECTORY, TRAIN_FEATURES_CSV, VERIFY_FEATURES_CSV

# Explicit allowlist: only these columns are used as model input. source_file and any other columns are excluded.
FEATURE_COLS = ["max_power", "mean_power", "std_power", "energy_sum"]
LABEL_COL = "label"
REQUIRED_COLS = FEATURE_COLS + [LABEL_COL]


def load_and_split_data(
    train_path: Path,
    verify_path: Path,
) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame, pd.Series]:
    """
    Load train and verify feature CSVs, split into X (features) and y (label).
    Uses only FEATURE_COLS for X; label column for y. source_file and other columns are excluded.
    Returns (X_train, y_train, X_verify, y_true). Fails if files or required columns are missing or if NaNs in features/label.
    """
    train_path = Path(train_path)
    verify_path = Path(verify_path)
    if not train_path.is_file():
        raise FileNotFoundError(f"Training CSV not found: {train_path}")
    if not verify_path.is_file():
        raise FileNotFoundError(f"Verification CSV not found: {verify_path}")

    train_df = pd.read_csv(train_path)
    verify_df = pd.read_csv(verify_path)

    if train_df.empty:
        raise ValueError(f"Training CSV is empty: {train_path}")
    if verify_df.empty:
        raise ValueError(f"Verification CSV is empty: {verify_path}")

    for name, df in [("train", train_df), ("verify", verify_df)]:
        missing = [c for c in REQUIRED_COLS if c not in df.columns]
        if missing:
            raise ValueError(f"{name} CSV missing required columns: {missing}")

    for name, df in [("train", train_df), ("verify", verify_df)]:
        check = df[REQUIRED_COLS]
        if check.isna().any().any():
            raise ValueError(f"{name} CSV has NaNs in feature or label columns; drop or fill before training.")

    X_train = train_df[FEATURE_COLS].copy()
    y_train = train_df[LABEL_COL]
    X_verify = verify_df[FEATURE_COLS].copy()
    y_true = verify_df[LABEL_COL]

    return X_train, y_train, X_verify, y_true


def train_model(X_train: pd.DataFrame, y_train: pd.Series) -> RandomForestClassifier:
    """
    Fit a Random Forest classifier on the training data. random_state=42 for reproducibility.
    Does not mutate X_train or y_train; only the returned model is modified by fit.
    """
    print("Initializing and training the Random Forest model...")
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    return model


def evaluate_model(
    model: RandomForestClassifier,
    X_verify: pd.DataFrame,
    y_true: pd.Series,
) -> None:
    """
    Predict on verification set, compute accuracy, and print classification report.
    y_true is used only for comparison; predictions are made only from X_verify.
    """
    y_pred = model.predict(X_verify)
    accuracy = accuracy_score(y_true, y_pred)
    print(f"Verification accuracy: {accuracy:.2%}")
    print(classification_report(y_true, y_pred))


def save_model(
    model: RandomForestClassifier,
    output_dir: Path,
    filename: str,
) -> None:
    """
    Create output_dir if needed and save the model with joblib. Overwrites existing file.
    Treat the .joblib file as an immutable binary; only the pipeline should write to it.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    file_path = output_dir / filename
    joblib.dump(model, file_path)
    print(f"Model saved to {file_path}")


def main() -> None:
    train_file = TRAIN_FEATURES_CSV
    verify_file = VERIFY_FEATURES_CSV
    X_train, y_train, X_verify, y_true = load_and_split_data(train_file, verify_file)
    trained_model = train_model(X_train, y_train)
    evaluate_model(trained_model, X_verify, y_true)
    save_model(trained_model, MODELS_DIRECTORY, MODEL_FILENAME)


if __name__ == "__main__":
    main()
